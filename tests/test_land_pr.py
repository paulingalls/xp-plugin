import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import xp
from test_land import commit, fake_gh, free_patch, git, manifest, ns, proof_check, setup_command
from xpcore import cards, land

URL = "https://example.test/pull/232"


def run_land(root):
    return subprocess.run(
        [sys.executable, xp.__file__, "free", "land", "fix"],
        cwd=root,
        capture_output=True,
        text=True,
    )


def test_land_again_edits_the_open_pr_instead_of_creating(tmp_path, monkeypatch):
    gh = fake_gh(tmp_path, monkeypatch)
    root, data, wt = free_patch(tmp_path, monkeypatch)
    first = run_land(root)
    assert first.returncode == 0, first.stderr
    assert gh.read_text().count("pr create") == 1

    (data / "plan.md").write_text("#### free-fix — g   [in-progress]\nAcceptance: python3 -c 1\n")
    (data / "stories" / "free-fix").mkdir(parents=True, exist_ok=True)
    (data / "stories" / "free-fix" / "review-2.md").write_text("ok\n")
    commit(wt, {"more.txt": "x\n"}, "fix review")
    (tmp_path / "gh-view.json").write_text(json.dumps({"state": "OPEN", "url": URL}))
    gh.unlink()

    second = run_land(root)
    assert second.returncode == 0, second.stderr
    calls = gh.read_text()
    assert "pr view free-fix-x --json state,url" in calls
    assert "pr create" not in calls
    edit = next(line for line in calls.splitlines() if line.startswith("pr edit"))
    assert edit.startswith(f"pr edit {URL} --title g --body ")
    assert "review-2.md" in calls
    assert URL in second.stdout
    assert "after it merges, run `xp.py free post-merge free-fix`" in second.stdout
    assert git(root, "ls-remote", "origin", "free-fix-x").split()[0] == git(wt, "rev-parse", "HEAD")


def test_merged_pr_is_not_edited_a_new_one_is_created(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    (tmp_path / "gh-view.json").write_text(json.dumps({"state": "MERGED", "url": URL}))
    free_patch(tmp_path, monkeypatch)
    assert land.cmd_free_land(ns("fix")) == 0
    calls = gh.read_text()
    assert calls.count("pr create --base main --head free-fix-x --title f --body") == 1
    assert "pr edit" not in calls
    assert "after it merges, run" in capsys.readouterr().out


def test_free_land_redirected_output_preserves_execution_order(tmp_path, monkeypatch):
    fake_gh(tmp_path, monkeypatch)
    root, _, _ = free_patch(tmp_path, monkeypatch, acceptance="printf 'acceptance-marker\\n'")
    hook = root / ".git" / "hooks" / "pre-push"
    hook.write_text("#!/bin/sh\necho pre-push-marker >&2\n")
    hook.chmod(0o755)
    env = os.environ.copy()
    env.pop("PYTHONUNBUFFERED", None)
    path = tmp_path / "land.log"
    with path.open("w") as log:
        proc = subprocess.run(
            [sys.executable, str(Path(xp.__file__).resolve()), "free", "land", "fix"],
            cwd=root,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    output = path.read_text()
    assert proc.returncode == 0, output
    assert output.count("acceptance-marker") == 1, output
    assert output.count("pre-push-marker") == 1, output
    assert output.index("acceptance-marker") < output.index("pre-push-marker"), output


def test_free_patch_lands_by_pr_then_tags_after_the_merge(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, data, wt = free_patch(tmp_path, monkeypatch)
    (data / "stories" / "free-fix").mkdir(parents=True)
    (data / "stories" / "free-fix" / "review-1.md").write_text("ok\n")
    assert land.cmd_free_land(ns("fix")) == 0
    called = gh.read_text()
    assert "pr create --base main --head free-fix-x --title f --body free-fix: f" in called
    assert "review-1.md" in called and "--fill" not in called
    assert git(root, "ls-remote", "origin", "free-fix-x")
    with pytest.raises(SystemExit):
        land.cmd_free_post_merge(ns("fix"))
    assert "is not merged into main" in capsys.readouterr().err
    git(root, "merge", "-q", "--no-ff", "free-fix-x", "-m", "PR")
    git(root, "push", "-q", "origin", "main")
    assert land.cmd_free_post_merge(ns("fix")) == 0
    assert git(root, "cat-file", "-t", "v1.1.1") == "tag"
    assert cards.find_card("free-fix").status == "done" and not wt.exists()


def test_a_refused_push_shows_the_hook_output_that_names_the_red(tmp_path, monkeypatch, capfd):
    fake_gh(tmp_path, monkeypatch)
    root, _, _ = free_patch(tmp_path, monkeypatch)
    hook = root / ".git" / "hooks" / "pre-push"
    hook.write_text("#!/bin/sh\necho 'typecheck: 1 error in pacing.py' >&2\nexit 1\n")
    hook.chmod(0o755)
    with pytest.raises(SystemExit):
        land.cmd_free_land(ns("fix"))
    assert "typecheck: 1 error in pacing.py" in capfd.readouterr().err
    assert not git(root, "ls-remote", "origin", "free-fix-x")


def test_free_land_trial_merges_the_fetched_origin_trunk_clean_tree(tmp_path, monkeypatch):
    gh = fake_gh(tmp_path, monkeypatch)
    trace = tmp_path / "proof"
    setup = tmp_path / "setup"
    files = {**manifest("1.1.1"), "check.py": proof_check(trace, setup)}
    root, data, wt = free_patch(tmp_path, monkeypatch, "python3 check.py", files)
    setup_command(root, setup)
    tip = git(wt, "rev-parse", "HEAD")
    tree = git(wt, "rev-parse", "HEAD^{tree}")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(tmp_path / "origin.git"), str(other))
    git(other, "config", "user.email", "t@example.com")
    git(other, "config", "user.name", "t")
    commit(other, {"merged.txt": "ok\n"}, "pushed elsewhere")
    git(other, "push", "-q", "origin", "main")
    assert land.cmd_free_land(ns("fix")) == 0
    assert "pr create" in gh.read_text()
    status, branch, probe, tested, parents = trace.read_text().splitlines()
    assert status == branch == "" and probe != tip
    assert setup.read_text().splitlines() == [str(wt), "", probe, tested]
    assert parents == f"{tip} {git(other, 'rev-parse', 'HEAD')}"
    assert tested == (data / "stories" / "free-fix" / "tested_tree").read_text().strip()
    assert tested != tree and git(wt, "status", "--porcelain") == ""
    assert git(wt, "branch", "--show-current") == "free-fix-x"
    assert git(wt, "rev-parse", "HEAD", "HEAD^{tree}").splitlines() == [tip, tree]


def test_free_land_without_origin_merges_local_trunk_and_says_so(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, _, _ = free_patch(tmp_path, monkeypatch)
    git(root, "remote", "remove", "origin")
    assert land.cmd_free_land(ns("fix")) == 0
    out = capsys.readouterr().out
    assert "no remote named origin; using the local main" in out
    assert "open the PR to main by hand" in out and not gh.exists()


def test_free_land_walls_the_version_before_the_pr(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, _, _ = free_patch(tmp_path, monkeypatch, files={"fix.txt": "x\n"})
    git(root, "tag", "v1.1.0")
    with pytest.raises(SystemExit) as exit_:
        land.cmd_free_land(ns("fix"))
    assert exit_.value.code == 2 and "tag v1.1.0 already exists" in capsys.readouterr().err
    assert not gh.exists() and not git(root, "ls-remote", "origin", "free-fix-x")


def test_free_land_records_evidence_and_trial_tree(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    trace = tmp_path / "acceptance-ran"
    command = f"touch {trace}; exit 1"
    root, data, wt = free_patch(tmp_path, monkeypatch, acceptance=command)
    commit(root, {"trunk.txt": "t\n"}, "trunk moved")
    git(root, "push", "-q", "origin", "main")
    branch_tree = git(wt, "rev-parse", "HEAD^{tree}")
    assert xp.main(["free", "land", "fix", "--tested-by", "legs green on abc"]) == 0
    assert not trace.exists() and not (data / "logs" / "free-fix-acceptance.log").exists()
    assert "Not hook-verified at land: legs green on abc" in gh.read_text().splitlines()
    assert "pr create --base main --head free-fix-x --title f --body" in gh.read_text()
    assert f"warning: skipped Acceptance `{command}`: legs green on abc" in capsys.readouterr().out
    assert git(wt, "status", "--porcelain") == "" and not (wt / "trunk.txt").exists()
    git(root, "merge", "-q", "--no-ff", "free-fix-x", "-m", "PR")
    git(root, "push", "-q", "origin", "main")
    tree = (data / "stories" / "free-fix" / "tested_tree").read_text().strip()
    assert tree == git(root, "rev-parse", "HEAD^{tree}") and tree != branch_tree


@pytest.mark.parametrize("override", [False, True])
def test_free_land_conflict_still_refuses(tmp_path, monkeypatch, capsys, override):
    gh = fake_gh(tmp_path, monkeypatch)
    root, data, wt = free_patch(tmp_path, monkeypatch)
    before = commit(wt, {"collision": "patch\n"}, "patch")
    target = commit(root, {"collision": "trunk\n"}, "trunk")
    git(root, "push", "-q", "origin", "main")
    with pytest.raises(SystemExit) as exc:
        xp.main(["free", "land", "fix", *(["--tested-by", "r"] if override else [])])
    assert exc.value.code == 2
    assert "origin/main does not merge cleanly into free-fix-x" in capsys.readouterr().err
    assert git(wt, "status", "--porcelain") == "" and git(wt, "rev-parse", "HEAD") == before
    assert git(root, "rev-parse", "HEAD") == target
    assert not gh.exists() and not (data / "stories" / "free-fix" / "tested_tree").exists()
