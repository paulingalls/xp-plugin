import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

from xpcore import gitx
from xpcore.config import LEFTHOOK_CONFIGS, data_root, load_config, refuse

SLOTS = {
    "sprint-open": ("{id}-sprint-open", "lifecycle_command", "sprint"),
    "sprint-close": ("{id}-sprint-close", "lifecycle_command", "sprint"),
    "suite": ("sprint-{id}-sprint-hook", None, "sprint"),
    "spawn": ("{id}-worktree-setup", "worktree_setup", "story"),
    "land": ("{id}-land-setup", "worktree_setup", "story"),
    "acceptance": ("{id}-acceptance", None, "story"),
    "story-close": ("{id}-story-close", "lifecycle_command", "story"),
    "teardown": ("{id}-worktree-teardown", "worktree_teardown", "story"),
    "post-setup": ("{id}-post-merge-setup", "worktree_setup", "free"),
    "post-acceptance": ("{id}-post-merge", None, "free"),
}


def slot_id(slot, identity):
    return SLOTS[slot][0].format(id=identity)


def enabled_ids(group, identity):
    return [
        slot_id(slot, identity)
        for slot, (_, key, owner) in SLOTS.items()
        if owner == group and (key is None or configured(key))
    ]


def stream(argv: list[str], cwd, log, env: dict[str, str] | None = None) -> int:
    """Echo live and tee verbatim; the log is what the refusal points at."""
    head = gitx.git("rev-parse", "--verify", "--quiet", "HEAD", cwd=cwd, check=False)
    log.write(f"$ {shlex.join(argv)}\nxp-hook-head: {head or 'none'}\n")
    log.flush()
    try:
        proc = subprocess.Popen(
            argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env
        )
    except OSError as exc:
        log.write(f"{exc}\n")
        print(exc, file=sys.stderr)
        log.write("xp-hook-exit: 127\n")
        log.flush()
        return 127
    line = "\n"
    for line in proc.stdout:
        sys.stdout.write(line)
        log.write(line)
    rc = proc.wait()
    log.write(("" if line.endswith("\n") else "\n") + f"xp-hook-exit: {rc}\n")
    log.flush()
    return rc


def record_runs(path):
    records = []
    runs = re.split(r"^\$ [^\n]+\nxp-hook-head: ([^\n]+)\n", path.read_text(), flags=re.M)
    for head, output in zip(runs[1::2], runs[2::2], strict=True):
        lines = output.splitlines()
        exit_ = (
            lines.pop().removeprefix("xp-hook-exit: ")
            if lines and re.fullmatch(r"xp-hook-exit: -?\d+", lines[-1])
            else "unknown"
        )
        records.append((exit_, head, lines))
    return records


def log_path(log_id: str) -> Path:
    path = data_root() / "logs" / f"{log_id}.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def check_files(card) -> None:
    if not card.files or card.field("Files").endswith(","):
        refuse(
            f"{card.id} Files: use a nonempty, comma-separated list on one line,"
            " e.g. Files: a.py, b.py; edit the card in plan.md, then run again"
        )


def check_acceptance(card_id: str, line: str) -> None:
    result = subprocess.run(["sh", "-n", "-c", line], capture_output=True, text=True)
    if result.returncode:
        refuse(
            f"{card_id} Acceptance: {result.stderr.strip()};"
            " fix the card's Acceptance: line in plan.md, then run again"
        )


def run_acceptance(line: str, cwd, log_id: str) -> int:
    """The card's line, as a shell would run it from the repo root; its exit code is the
    verdict. The agents that write cards have that shell already."""
    with open(log_path(log_id), "a") as log:
        return stream(["sh", "-c", line], cwd, log)


def sprint_hook(root: Path) -> list[str]:
    if any((root / name).is_file() for name in LEFTHOOK_CONFIGS):
        return ["lefthook", "run", "sprint"]
    script = root / ".githooks" / "sprint"
    if script.is_file() and os.access(script, os.X_OK):
        return [str(script)]
    refuse(
        f"no sprint hook in {root}: neither a lefthook config (`lefthook run sprint`) nor an"
        " executable .githooks/sprint; run xp.py setup, or add one of them"
    )


def run_sprint_hook(root: Path, log_id: str) -> int:
    """LEFTHOOK=0 or LEFTHOOK_EXCLUDE in the lead's shell makes lefthook exit 0 having run
    nothing; the release suite must not inherit either."""
    argv = sprint_hook(root)
    env = {k: v for k, v in os.environ.items() if not k.startswith("LEFTHOOK")}
    with open(log_path(log_id), "a") as log:
        return stream(argv, root, log, env)


def configured(key: str) -> str:
    return str(load_config().get(key) or "")


def project_command(slot: str, cwd: Path, identity: str, *args: str) -> tuple[str, int]:
    line = configured(SLOTS[slot][1])
    if not line:
        return "", 0
    command = f"{line} {shlex.join(args)}" if args else line
    return line, run_acceptance(command, cwd, slot_id(slot, identity))


def lifecycle(event: str, identity: str, cwd: Path) -> None:
    log_id = slot_id(event, identity)
    line, rc = project_command(event, cwd, identity, event, identity)
    if rc:
        refuse(
            f"lifecycle_command {event} `{line}` exited {rc}; read {log_path(log_id)},"
            " fix the command and run again"
        )
