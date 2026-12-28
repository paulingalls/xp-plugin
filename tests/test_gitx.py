import subprocess

import pytest
from xpcore import gitx


def sh(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def commit(cwd, name, text, message):
    (cwd / name).write_text(text)
    sh(cwd, "add", "-A")
    sh(cwd, "commit", "-qm", message)


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    sh(path, "init", "-q", "-b", "main")
    sh(path, "config", "user.email", "t@example.com")
    sh(path, "config", "user.name", "t")
    commit(path, "a.txt", "one\n", "init")
    return path


def test_git_error_names_the_command(repo):
    with pytest.raises(gitx.GitError, match="git rev-parse no-such-ref"):
        gitx.git("rev-parse", "no-such-ref", cwd=repo)
    assert gitx.git("rev-parse", "no-such-ref", cwd=repo, check=False) == "no-such-ref"


def test_missing_commit_ref(repo):
    assert not gitx.ref_exists("nope", repo)


def test_porcelain_keeps_leading_space(repo):
    (repo / "a.txt").write_text("changed\n")
    assert gitx.git("status", "--porcelain", "--untracked-files=no", cwd=repo) == " M a.txt"


def test_git_error_keeps_both_complete_stripped_streams(repo):
    alias = "alias.fail=!printf '  o1\\no2\\n\\n'; printf '\\n e1\\ne2  \\n' >&2; exit 1"
    args = ("-c", alias, "fail")
    with pytest.raises(gitx.GitError) as exc:
        gitx.git(*args, cwd=repo)
    prefix = f"git {' '.join(args)}: "
    assert str(exc.value).startswith(prefix)
    assert str(exc.value)[len(prefix) :] == "o1\no2\ne1\ne2"


def test_fork_point_and_ranges(repo):
    base = gitx.head(repo)
    sh(repo, "switch", "-qc", "story")
    commit(repo, "b.txt", "two\n", "add b")
    sh(repo, "switch", "-q", "main")
    commit(repo, "c.txt", "three\n", "add c")
    assert gitx.log_range(base, "story", repo).endswith(" add b")
    assert gitx.range_map(base, "story", repo).startswith("## Commit range ")
    assert " b.txt " in gitx.range_map(base, "story", repo) and "+two" not in gitx.range_map(
        base, "story", repo
    )


def test_worktree_add_and_remove(repo, tmp_path):
    tree = tmp_path / "data" / "worktrees" / "story-001"
    gitx.worktree_add(tree, "story-001-x", "main", cwd=repo)
    assert gitx.common_dir(tree) == (repo / ".git").resolve()
    (tree / "build.log").write_text("ignored output")
    gitx.worktree_remove(tree, cwd=repo)
    assert not tree.exists() and gitx.ref_exists("refs/heads/story-001-x", repo)
    gitx.worktree_add(tree, "story-001-x", "main", cwd=repo)


def branch_with_two_commits(repo):
    sh(repo, "switch", "-qc", "s")
    commit(repo, "b.txt", "two\n", "add b")
    commit(repo, "c.txt", "three\n", "add c")
    sh(repo, "switch", "-q", "main")
    commit(repo, "d.txt", "four\n", "trunk moved")


def test_merged_how_tells_merge_squash_and_unmerged_apart(repo):
    branch_with_two_commits(repo)
    assert gitx.merged_how("s", "HEAD", repo) == ""
    sh(repo, "merge", "-q", "--squash", "s")
    sh(repo, "commit", "-qm", "squashed")
    assert gitx.merged_how("s", "HEAD", repo) == "squash"
    sh(repo, "reset", "-q", "--hard", "HEAD~")
    sh(repo, "merge", "-q", "--no-ff", "s", "-m", "merged")
    assert gitx.merged_how("s", "HEAD", repo) == "merge"


def test_merged_how_sees_a_rebase_merge_and_a_half_applied_branch(repo):
    branch_with_two_commits(repo)
    sh(repo, "cherry-pick", "s~")
    assert gitx.merged_how("s", "HEAD", repo) == ""
    sh(repo, "cherry-pick", "s")
    assert gitx.merged_how("s", "HEAD", repo) == "squash"
