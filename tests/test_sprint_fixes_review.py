import os
import subprocess

import pytest
import xp
from test_land import commit, fake_gh, git, make_project
from xpcore import launch

pytest_plugins = ["test_sprint_fixer"]


@pytest.mark.parametrize("returncode", [0, 1])
def test_fixes_review_requires_a_successful_written_file(repo, monkeypatch, capsys, returncode):
    _, data = repo
    out = data / "sprints" / "1" / "review-1.fixes.md"

    def run_agent(role, prompt, cwd, log_id):
        if role == "fixer":
            commit(cwd, {"changed.txt": "fix"}, "fix")
        if role == "reviewer":
            if returncode:
                out.write_text("partial findings\n")
            return subprocess.CompletedProcess([], returncode, "plausible findings\n", "")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    with pytest.raises(SystemExit) as exit_:
        xp.main(["sprint", "review", "1"])
    assert exit_.value.code == 1
    output = capsys.readouterr()
    assert str(data / "logs" / "sprint-1-reviewer-1-fixes.log") in output.err
    assert "xp.py sprint land" not in output.out
    assert "reviewed:" not in (out.read_text() if out.exists() else "")


@pytest.mark.parametrize("evidence", ["fixes", "angles", "legacy", "absent"])
def test_sprint_land_discloses_commits_after_last_recorded_round(tmp_path, monkeypatch, evidence):
    root, data = make_project(tmp_path, monkeypatch, config="trunk: main\nversioning: off\n")
    (data / "plan.md").write_text("## Sprint 1 — s\n")
    base = git(root, "rev-parse", "origin/main")
    git(root, "switch", "-qc", "sprint-1")
    hook = root / ".githooks" / "sprint"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\nexit 0\n")
    hook.chmod(0o755)
    older = commit(root, {"site.txt": "older"}, "older review")
    angle = commit(root, {"site.txt": "angle"}, "angle review")
    fixes = commit(root, {"site.txt": "fixes"}, "fixes review")
    folder = data / "sprints" / "1"
    folder.mkdir(parents=True)
    seen = base
    if evidence != "absent":
        (folder / "review-11.design.md").write_text("unstamped newer round\n")
        old = folder / "review-9.fixes.md"
        old.write_text("old findings\n")
        if evidence != "legacy":
            old.write_text(f"old findings\nreviewed: {older}\n")
            (folder / "review-10.test-vacuity.md").write_text(f"angle\nreviewed: {angle}\n")
            # The lead's walk record shares the review-<n>.<name>.md shape and quotes review output.
            (folder / "review-10.walk.md").write_text(f"pasted\nreviewed: {'0' * 40}\n")
            seen = angle
            if evidence == "fixes":
                (folder / "review-10.fixes.md").write_text(f"fixes\nreviewed: {fixes}\n")
                seen = fixes
        os.utime(old, (4_000_000_000, 4_000_000_000))
    tip = commit(root, {"lead.txt": "later"}, "later lead work")
    gh = fake_gh(tmp_path, monkeypatch)
    assert xp.main(["sprint", "land", "1"]) == 0
    lines = [line for line in gh.read_text().splitlines() if line.startswith("unreviewed:")]
    assert lines == [f"unreviewed: {seen[:10]}..{tip[:10]}"]
