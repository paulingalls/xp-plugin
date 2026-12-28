import xp
from test_land import commit, fake_gh, git, make_project
from test_sprint import merge_on_trunk


def test_post_merge_empty_slate_preserves_every_remote_ref(tmp_path, monkeypatch, fake_retro):
    root, data = make_project(
        tmp_path,
        monkeypatch,
        config="trunk: main\nversioning: off\nroles:\n  reviewer: claude/opus\n",
    )
    (data / "plan.md").write_text("## Sprint 1 — empty\n")
    git(root, "switch", "-qc", "sprint-1")
    (data / "sprint_branch").write_text("sprint-1\n")
    hook = root / ".githooks/sprint"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\nexit 0\n")
    hook.chmod(0o755)
    commit(root, {"work": "release"}, "sprint")
    git(root, "push", "-q", "origin", "HEAD:unrelated")
    fake_gh(tmp_path, monkeypatch)
    assert xp.main(["sprint", "land", "1"]) == 0
    merge_on_trunk(root)
    before = git(root, "ls-remote", "--heads", "origin")
    assert xp.main(["sprint", "post-merge", "1"]) == 0
    assert git(root, "ls-remote", "--heads", "origin") == before
