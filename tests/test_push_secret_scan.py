"""Consumer push hooks scan outgoing history using real Git and gitleaks."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

XP = Path(__file__).resolve().parents[1] / "plugins/xp-plugin/scripts/xp.py"
ZERO = "0" * 40


@pytest.fixture
def consumer(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name in ("git", "gitleaks"):
        executable = shutil.which(name)
        assert executable, f"{name} must be installed"
        (bin_dir / name).symlink_to(executable)
    home = tmp_path / "home"
    home.mkdir()
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_") and key != "XP_AGENT"
    }
    env.update(
        PATH=f"{bin_dir}:/usr/bin:/bin",
        HOME=str(home),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_AUTHOR_NAME="Push Test",
        GIT_AUTHOR_EMAIL="push@example.invalid",
        GIT_COMMITTER_NAME="Push Test",
        GIT_COMMITTER_EMAIL="push@example.invalid",
        XP_DATA=str(tmp_path / "data"),
    )
    repo = tmp_path / "consumer"
    repo.mkdir()

    def run(*args, cwd=repo, input=None, check=True):
        result = subprocess.run(args, cwd=cwd, env=env, input=input, text=True, capture_output=True)
        if check:
            assert result.returncode == 0, result.stdout + result.stderr
        return result

    def git(*args, **kwargs):
        return run("git", *args, **kwargs)

    def commit(text):
        (repo / "payload").write_text(text)
        git("add", ".")
        git("commit", "-m", "fixture")
        return git("rev-parse", "HEAD").stdout.strip()

    def install():
        run(sys.executable, str(XP), "setup")
        assert git("config", "core.hooksPath").stdout.strip() == ".githooks"
        assert not (repo / "lefthook.yml").exists()
        hook = repo / ".githooks/pre-push"
        source = hook.read_text()
        assert "edit_me tests" in source
        hook.write_text(source.replace("edit_me tests", "true"))
        return hook

    git("init", "-b", "main")
    (repo / ".gitleaks.toml").write_text(
        'title = "Synthetic push test"\n'
        '[[rules]]\nid = "synthetic"\ndescription = "Synthetic marker"\n'
        "regex = '''XP_SYNTHETIC_SECRET_[A-Z]+'''\n"
    )
    base = commit("clean")
    remote = tmp_path / "remote.git"
    git("init", "--bare", str(remote))
    return repo, remote, git, commit, install, run, base


def remote_tip(git, remote):
    return git("--git-dir", str(remote), "rev-parse", "refs/heads/topic").stdout.strip()


def test_push_excludes_published_trunk_but_refuses_outgoing_secret(consumer):
    _, remote, git, commit, install, _, _ = consumer
    git("remote", "add", "origin", str(remote))
    git("branch", "topic")
    commit("XP_SYNTHETIC_SECRET_PUBLISHED")
    commit("clean")
    git("push", "origin", "main", "topic")
    git("checkout", "topic")
    git("merge", "origin/main", "--no-ff", "--no-edit")
    merged = git("rev-parse", "HEAD").stdout.strip()
    git("checkout", "-b", "secret")
    secret = commit("XP_SYNTHETIC_SECRET_OUTGOING")
    git("checkout", "topic")
    install()

    pushed = git("push", "origin", "topic", check=False)
    assert pushed.returncode == 0, pushed.stdout + pushed.stderr
    assert remote_tip(git, remote) == merged

    refused = git("push", "origin", f"{secret}:refs/heads/topic", check=False)
    assert refused.returncode != 0, refused.stdout + refused.stderr
    assert "an outgoing commit carries a secret" in refused.stderr
    assert remote_tip(git, remote) == merged


def test_spaced_bare_path_push_excludes_published_and_refuses_outgoing_secrets(consumer):
    _, remote, git, commit, install, _, _ = consumer
    spaced_remote = remote.with_name("remote with space.git")
    remote.rename(spaced_remote)
    remote = spaced_remote
    commit("XP_SYNTHETIC_SECRET_PUBLISHED")
    commit("clean")
    git("push", str(remote), "HEAD:refs/heads/topic")
    git("fetch", str(remote), "topic:topic")
    git("checkout", "topic")
    tip = commit("new clean")
    git("checkout", "-b", "secret")
    secret = commit("XP_SYNTHETIC_SECRET_OUTGOING")
    git("checkout", "topic")
    assert not git("for-each-ref", "refs/remotes").stdout
    install()

    pushed = git("push", str(remote), "topic", check=False)
    assert pushed.returncode == 0, pushed.stdout + pushed.stderr
    assert remote_tip(git, remote) == tip

    refused = git("push", str(remote), f"{secret}:refs/heads/topic", check=False)
    assert refused.returncode != 0, refused.stdout + refused.stderr
    assert "an outgoing commit carries a secret" in refused.stderr
    assert remote_tip(git, remote) == tip

    new_ref = ("--git-dir", str(remote), "show-ref", "--verify", "--quiet", "refs/heads/new-secret")
    assert git(*new_ref, check=False).returncode == 1
    refused = git("push", str(remote), f"{secret}:refs/heads/new-secret", check=False)
    assert refused.returncode != 0, refused.stdout + refused.stderr
    assert "an outgoing commit carries a secret" in refused.stderr
    assert secret in refused.stdout + refused.stderr
    assert git(*new_ref, check=False).returncode == 1
    assert remote_tip(git, remote) == tip


@pytest.mark.parametrize("existing", [False, True])
def test_installed_hook_refuses_missing_remote_argument(consumer, existing):
    _, _, _, _, install, run, base = consumer
    hook = install()
    advertised = base if existing else ZERO
    result = run(
        str(hook),
        input=f"refs/heads/main {base} refs/heads/main {advertised}\n",
        check=False,
    )
    assert result.returncode != 0, result.stdout + result.stderr
    assert "pre-push remote name" in result.stderr
    assert 'pass "$1"' in result.stderr


def test_installed_hook_refuses_unresolvable_advertised_sha(consumer):
    _, _, _, _, install, run, base = consumer
    hook = install()
    missing = "1" * 40
    result = run(
        str(hook),
        "origin",
        input=f"refs/heads/main {base} refs/heads/main {missing}\n",
        check=False,
    )
    assert result.returncode != 0, result.stdout + result.stderr
    assert f"refs/heads/main is at {missing}" in result.stderr
    assert "git fetch" in result.stderr
