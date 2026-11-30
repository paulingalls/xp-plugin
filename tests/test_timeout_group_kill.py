import contextlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time

import pytest
import xp
from test_land import commit, make_project
from test_milestones import label
from xpcore import records, session


def running(pid):
    result = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    return bool(result.stdout.strip()) and not result.stdout.strip().startswith("Z")


@pytest.fixture
def process_tree(tmp_path):
    markers = tmp_path / "processes"
    markers.mkdir()
    script = markers / "worker.py"
    script.write_text(
        "import json, os, subprocess, sys, time\n"
        "from pathlib import Path\n"
        "directory = Path(__file__).parent\n"
        "role = sys.argv[1]\n"
        "identity = dict(pid=os.getpid(), parent=os.getppid(), group=os.getpgrp(), "
        "parent_group=os.getpgid(os.getppid()), expiry=time.monotonic() + 30)\n"
        "(directory / role).write_text(json.dumps(identity))\n"
        "if role == 'worker':\n"
        "    child = subprocess.Popen([sys.executable, __file__, 'grandchild'])\n"
        "    (directory / 'spawned').write_text(str(child.pid))\n"
        "time.sleep(30)\n"
    )
    command = (
        f"echo $$ > {shlex.quote(str(markers / 'shell'))}; "
        "echo partial; echo diagnostic >&2; "
        f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} worker "
        "</dev/null >/dev/null 2>&1 & wait"
    )

    def pids():
        found = []
        for name in ("shell", "worker", "spawned", "grandchild"):
            path = markers / name
            if path.exists():
                value = path.read_text()
                found.append(
                    json.loads(value)["pid"] if name in ("worker", "grandchild") else int(value)
                )
        return found

    try:
        yield markers, command
    finally:
        # Stop spawning parents first, then reread records to catch a concurrent spawn.
        for pid in pids():
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        time.sleep(0.05)
        for pid in pids():
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)


@pytest.mark.parametrize("path", ["bug", "mint", "interrupt"])
def test_timeout_stops_descendants(tmp_path, monkeypatch, capsys, process_tree, path):
    root, data = make_project(tmp_path, monkeypatch, config="trunk: main\ngithub_issues: off\n")
    (data / "plan.md").write_text("# Plan\n")
    markers, command = process_tree
    monkeypatch.setattr(records, "TIMEOUT", 60 if path == "interrupt" else 1)
    monkeypatch.setattr(session, "MEASURE_TIMEOUT", 1)
    if path == "mint":
        commit(
            root,
            {
                ".xp/milestones.md": f"## Failing\nMeasure: {command}\n"
                "## Following\nMeasure: echo remaining\n"
            },
            "goals",
        )
    started = time.monotonic()
    if path == "interrupt":

        def interrupt(signum, frame):
            raise KeyboardInterrupt

        previous = signal.signal(signal.SIGALRM, interrupt)
        try:
            signal.setitimer(signal.ITIMER_REAL, 0.5)
            with pytest.raises(KeyboardInterrupt):
                xp.main(
                    [
                        "bug",
                        "--claim",
                        "descendants survive",
                        "--falsifier",
                        command,
                        "--files",
                        "a.py",
                    ]
                )
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)
        assert not (data / "work.md").exists()
    elif path == "bug":
        with pytest.raises(SystemExit) as exc:
            xp.main(
                ["bug", "--claim", "descendants survive", "--falsifier", command, "--files", "a.py"]
            )
        assert exc.value.code == 2
        assert "falsifier ran past 1s; pass a narrower command" in capsys.readouterr().err
        assert not (data / "work.md").exists()
    else:
        assert xp.main(["free", "patch"]) == 0
        out = capsys.readouterr().out.splitlines()
        lines = out[out.index(session.BEGIN) + 1 : out.index(session.END)]
        assert all(text in lines[0] for text in ("Failing —", "partial", "diagnostic", "timed out"))
        assert lines[1].startswith("Following — remaining ")
        assert all(re.search(label(root), line) for line in lines)
    assert time.monotonic() - started < 5
    worker = json.loads((markers / "worker").read_text())
    grandchild = json.loads((markers / "grandchild").read_text())
    shell = int((markers / "shell").read_text())
    assert worker["parent"] == shell
    assert grandchild["parent"] == worker["pid"]
    assert int((markers / "spawned").read_text()) == grandchild["pid"]
    assert (
        worker["group"]
        == worker["parent_group"]
        == grandchild["group"]
        == grandchild["parent_group"]
    )
    deadline = time.monotonic() + 0.5
    while any(running(pid) for pid in (worker["pid"], grandchild["pid"])):
        if time.monotonic() >= deadline:
            break
        time.sleep(0.02)
    assert time.monotonic() < grandchild["expiry"]
    assert not running(grandchild["pid"]), "grandchild survived cleanup"
    assert not running(worker["pid"]), "worker survived cleanup"
