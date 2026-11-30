import subprocess
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
import xp
from test_land import commit, git, make_project
from xpcore import launch


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root, data = make_project(tmp_path, monkeypatch)
    (data / "plan.md").write_text(
        "## Sprint 1 — s\n\n#### story-001 — a   [done]\nAcceptance: true\n"
    )
    git(root, "switch", "-qc", "sprint-1")
    commit(root, {"changed.txt": "sprint work\n"}, "sprint work")
    return root, data


def test_review_finishes_concurrent_angles_before_test_vacuity(repo, monkeypatch):
    root, data = repo
    readers = ("design", "security", "state-lifecycle")
    entered = {name: Event() for name in readers}
    finished = {name: Event() for name in readers}
    release, vacuity = Event(), Event()
    calls, observed = [], {}
    folder = data / "sprints" / "1"

    def run_agent(role, prompt, cwd, log_id):
        assert cwd == root
        calls.append(log_id)
        if role == "fixer":
            assert vacuity.is_set()
            for name in (*readers, "test-vacuity"):
                assert f"finding from {name}\n" in prompt
            return subprocess.CompletedProcess([], 0, "fixed\n", "")
        assert role == "angle-reviewer"
        name = log_id.removeprefix("sprint-1-reviewer-1-")
        if name == "test-vacuity":
            vacuity.set()
            observed["finished"] = all(event.is_set() for event in finished.values())
            observed["reports"] = all(
                (folder / f"review-1.{reader}.md").is_file() for reader in readers
            )
        else:
            entered[name].set()
            assert release.wait(10), "read-only reviewer was never released"
            finished[name].set()
        return subprocess.CompletedProcess([], 0, f"finding from {name}\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    with ThreadPoolExecutor(max_workers=1) as runner:
        result = runner.submit(xp.main, ["sprint", "review", "1"])
        try:
            all_entered = all(event.wait(5) for event in entered.values())
            early = vacuity.wait(0.2)
        finally:
            release.set()
        assert result.result(timeout=10) == 0
    assert all_entered, "angles ran serially"
    assert not early, "test-vacuity started while read-only reviewers were held"
    assert observed == {"finished": True, "reports": True}
    assert sorted(calls) == sorted(
        [f"sprint-1-reviewer-1-{name}" for name in (*readers, "test-vacuity")]
        + ["sprint-1-fixer-1"]
    )
    assert calls[-2:] == ["sprint-1-reviewer-1-test-vacuity", "sprint-1-fixer-1"]


def test_review_refuses_angle_leftovers_before_fixer(repo, monkeypatch, capsys):
    root, _ = repo
    before = git(root, "rev-parse", "HEAD")
    calls = []

    def run_agent(role, prompt, cwd, log_id):
        calls.append(role)
        if log_id == "sprint-1-reviewer-1-test-vacuity":
            (cwd / "changed.txt").write_text("unrestored mutation\n")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    with pytest.raises(SystemExit) as exit_:
        xp.main(["sprint", "review", "1"])
    assert exit_.value.code == 2
    assert "fixer" not in calls
    err = capsys.readouterr().err
    assert f"the angle reviewers left uncommitted changes in {root}" in err
    assert f"git -C {root} status" in err
    assert "inspect and commit or discard" in err
    assert "xp.py sprint review 1" in err
    assert git(root, "rev-parse", "HEAD") == before
    assert (root / "changed.txt").read_text() == "unrestored mutation\n"
    assert git(root, "status", "--porcelain") == "M changed.txt"
