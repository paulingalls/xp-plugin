import subprocess

import pytest
import xp
from test_land import commit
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
