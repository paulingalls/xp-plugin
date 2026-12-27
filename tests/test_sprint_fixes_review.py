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
            commit(cwd, {"changed.txt": "fix\n" * 150}, "fix")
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


@pytest.mark.parametrize(
    ("commits", "reviewed"),
    [
        ([{"src/core.py": 149}], False),
        ([{"src/core.py": 150}], True),
        ([{"src/core.py": 100}, {"src/other.py": 60}], True),
        ([{"src/core.py": 100}, {"src/core.py": 0}], True),  # deleted lines count
        ([{"src/latest/attestation.py": 150}], True),
        (
            [
                {
                    "src/video/follow_tests/body.rs": 400,
                    "src/framing_tests.rs": 400,
                    "tests/test_x.py": 400,
                    "app/x.test.ts": 400,
                    "e2e/login.spec.ts": 400,
                    "docs/guide.md": 400,
                    "src/core.py": 149,
                }
            ],
            False,
        ),
    ],
)
def test_fixes_review_runs_only_for_a_large_fix_pass(repo, monkeypatch, capsys, commits, reviewed):
    data = repo[1]
    out = data / "sprints" / "1" / "review-1.fixes.md"
    roles = []

    def run_agent(role, prompt, cwd, log_id):
        roles.append(role)
        if role == "fixer":
            for files in commits:
                commit(cwd, {path: "x\n" * lines for path, lines in files.items()}, "fix")
        if role == "reviewer":
            out.write_text("no findings\n")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    assert xp.main(["sprint", "review", "1"]) == 0
    output = capsys.readouterr().out
    assert ("reviewer" in roles) is reviewed
    assert out.exists() is reviewed
    assert ("no fixes review: 149 lines outside tests and Markdown" in output) is not reviewed
    assert "xp.py sprint land 1" in output


def test_fixes_review_counts_an_angle_reviewers_commit(repo, monkeypatch):
    out = repo[1] / "sprints" / "1" / "review-1.fixes.md"

    def run_agent(role, prompt, cwd, log_id):
        if log_id == "sprint-1-reviewer-1-security":
            commit(cwd, {"src/angle.py": "x\n" * 500}, "against the charter")
        if role == "fixer":
            commit(cwd, {"src/core.py": "x\n" * 10}, "small fix")
        if role == "reviewer":
            out.write_text("no findings\n")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    assert xp.main(["sprint", "review", "1"]) == 0
    assert out.exists()
