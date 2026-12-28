from pathlib import Path

import pytest
import xp
from test_story import git, story
from test_story import repo as repo


@pytest.mark.parametrize(
    "command,case", [("story", "stray"), ("free", "stray"), ("story", "none"), ("story", "old")]
)
def test_land_names_only_new_external_worktrees(repo, capsys, command, case):
    root = Path.cwd()
    before = repo.parent / "existing"
    git("worktree", "add", "--detach", str(before), cwd=root)
    plan = repo / "plan.md"
    plan.write_text(plan.read_text().replace("Files: a.py\n", "Files: a.py\nAcceptance: true\n"))
    card_id = "story-002" if command == "story" else "free-checkouts"
    if command == "free":
        plan.write_text(
            plan.read_text() + "\n## Free\n#### free-checkouts — checkouts   [planned]\n"
            "Files: a.py\nAcceptance: true\n"
        )
    name = card_id.removeprefix("free-")
    assert xp.main([command, name]) == 0
    stray = repo.parent / "left behind"
    if case == "old":
        (story(repo, card_id) / "worktrees.before").unlink(missing_ok=True)
    if case != "none":
        git("worktree", "add", "--detach", str(stray), cwd=root)
        (stray / "sentinel").write_text("keep\n")
    if case == "stray":
        assert xp.main(["story", "story-001"]) == 0
        assert xp.main([command, name]) == 0
    if command == "story":
        git("checkout", "sprint-001", cwd=root)
    capsys.readouterr()
    assert xp.main([command, "land", name]) == 0
    warnings = [
        line for line in capsys.readouterr().out.splitlines() if line.startswith("warning:")
    ]
    if case == "stray":
        assert len(warnings) == 1
        assert "made since this story started" in warnings[0]
        assert "check that no running role is using it before" in warnings[0]
        assert f"git worktree remove {stray}" in warnings[0]
        assert str(before) not in warnings[0]
        parallel = repo / "worktrees" / "story-001"
        assert str(parallel) not in warnings[0]
        listed = git("worktree", "list", "--porcelain", cwd=root).stdout
        assert str(stray) in listed and str(parallel) in listed
    else:
        assert warnings == []
    if case != "none":
        assert (stray / "sentinel").read_text() == "keep\n"
