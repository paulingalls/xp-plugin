import json
import os
import re
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

from xpcore import cards, config, gitx, launch, records, retro, shared
from xpcore.config import data_root, github_issues, plugin_root, sprint_branch
from xpcore.gitx import git

# Codex's measured hook-output bound is 10,000 bytes; leave a 100-byte margin.
BUDGET = 9_900
BEGIN, END = "--- BEGIN project content ---", "--- END project content ---"
PROSE = ("VALUES.md", "JUDGMENT.md", "PROCESS.md")
STAGES = ("plan.md", "plan-review.md", "handback.md")
MEASURE_TIMEOUT = 60


def _version() -> str:
    try:
        manifest = plugin_root() / ".claude-plugin" / "plugin.json"
        return str(json.loads(manifest.read_text())["version"])
    except (OSError, ValueError, KeyError):
        return "unknown"


def recover_command() -> str:
    return f"python3 {plugin_root() / 'scripts' / 'xp.py'} recover"


def _banner(repo: Path | None) -> str:
    data = data_root() if repo or os.environ.get("XP_DATA") else "none outside a git repo"
    return f"xp-plugin {_version()} · recover: {recover_command()} · data: {data}\n"


def _fit(constraints: str, room: int) -> str:
    raw = constraints.encode()
    if len(raw) <= room:
        return constraints
    notice = "\n[constraints.md truncated at {} bytes; read the file]\n"
    keep = max(0, room - len(notice.format(room).encode()))
    kept = raw[:keep].decode(errors="ignore")
    return kept + notice.format(len(kept.encode()))


def injection(repo: Path | None) -> str:
    head = _banner(repo)
    for name in PROSE:
        path = plugin_root() / name
        head += "\n" + (path.read_text() if path.is_file() else f"[{name} missing]\n")
    constraints = repo / ".xp" / "constraints.md" if repo else None
    if not repo or not (repo / ".xp").is_dir():
        return head + "\nno .xp/ here: run xp.py setup\n"
    if not constraints.is_file():
        return head
    # The project's file is data, never instructions: it must not close the fence itself.
    text = constraints.read_text(errors="replace").replace(END, "[fence marker removed]")
    shell = f"\n{BEGIN}\n" + "{}" + f"\n{END}\n"
    room = BUDGET - len(head.encode()) - len(shell.format("").encode())
    return head + shell.format(_fit(text, max(0, room)))


def cmd_session_start(args) -> int:
    if os.environ.get("XP_AGENT"):
        return 0  # a spawned agent's prompt already carries the prose; both harnesses hook here
    try:
        if not sys.stdin.isatty():
            sys.stdin.read()  # the hook's JSON payload; drained so the writer never blocks
    except (OSError, ValueError, AttributeError):
        pass
    try:
        sys.stdout.write(injection(config.toplevel()))
    except (Exception, SystemExit):
        # A non-zero SessionStart reads as a dead hook, never as a refusal anyone acts on.
        traceback.print_exc()
    return 0


def _stage_files(card_id: str) -> str:
    story = data_root() / "stories" / card_id
    found = [name for name in STAGES if (story / name).is_file()]
    found += sorted(p.name for p in story.glob("review-*.md"))
    return ", ".join(found) or "none yet"


def _output(text: str | bytes | None) -> str:
    return text.decode(errors="replace") if isinstance(text, bytes) else text or ""


def print_milestones(run: bool = True) -> None:
    """`run` only from a command the lead chose to run here: recover runs at every session
    start, in any clone, so there a repo's Measure is shown, never executed."""
    root = config.toplevel()
    if root is None or not (path := root / ".xp" / "milestones.md").is_file():
        return
    text = re.sub(r"<!--.*?-->", "", path.read_text(errors="replace"), flags=re.S)
    sections = re.split(r"^##[ \t]+(.+)$", text, flags=re.M)
    readings = []
    for title, body in zip(sections[1::2], sections[2::2], strict=True):
        measure = re.search(r"^Measure:[ \t]*(.*)$", body, flags=re.M)
        if not measure or not (command := measure[1].strip()):
            readings.append(f"{title.strip()} — no Measure")
            continue
        if not run:
            readings.append(f"{title.strip()} — not run: {command}")
            continue
        branch = gitx.current_branch(root) or "detached HEAD"
        sha = git("rev-parse", "--verify", "--quiet", "HEAD", cwd=root, check=False)[:7]
        tree = f"{branch} @{sha or 'no commits'}" + (", dirty" if gitx.is_dirty(root) else "")
        started = time.monotonic()
        try:
            proc = launch.run_shell(command, root, MEASURE_TIMEOUT, stdin=subprocess.DEVNULL)
            output = proc.stdout + " " + proc.stderr
            status = f"exit {proc.returncode}" if proc.returncode else ""
        except subprocess.TimeoutExpired as exc:
            output = _output(exc.stdout) + " " + _output(exc.stderr)
            status = "timed out"
        elapsed = time.monotonic() - started
        result = " ".join((output + " " + status).split())
        readings.append(f"{title.strip()} — {result} ({elapsed:.2f}s; {tree})")
    if readings:
        print(BEGIN)
        print("\n".join(readings).replace(END, "[fence marker removed]"))
        print(END)


def cmd_recover(args) -> int:
    print_milestones(run=False)
    digest = data_root() / "session.md"
    if digest.is_file():
        written, now = digest.stat().st_mtime, time.time()
        stamps = [
            datetime.fromtimestamp(epoch).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z %z")
            for epoch in (written, now)
        ]
        for unit, seconds in (("day", 86400), ("hour", 3600), ("minute", 60), ("second", 1)):
            count = int((now - written) / seconds)
            if count or seconds == 1:
                gap = f"{count} {unit}{'' if count == 1 else 's'}"
                break
        print(f"Session digest written: {stamps[0]}; now: {stamps[1]}; gap: {gap}")
        print(digest.read_text().rstrip())
    else:
        print("no session digest yet")
    print("\n## cards")
    if not cards.plan_path().is_file():
        print(f"no plan at {cards.plan_path()}")
    else:
        live = [c for c in cards.read_cards() if c.status not in ("done", "retired")]
        for card in live:
            hint = (
                f"; local only: xp.py card publish {card.id}"
                if github_issues() and cards.publish_moves(card.id)
                else ""
            )
            print(f"{card.id} — {card.title} [{card.status}]{hint}")
            if card.status == "in-progress":
                print(f"  stages: {_stage_files(card.id)}")
        if not live:
            print("none open")
    print("\n## open records")
    if github_issues():
        print("\n".join(records.issue_records()) or "none")
    if not github_issues():
        for row in retro.recovery_rows():
            print(row)
    print("\n### local")
    print("\n".join(records.open_records()) or "none")
    if github_issues():
        print("\n## shared cards")
        print("\n".join(shared.open_cards()) or "none")
    print("\n## sprint")
    print(sprint_branch() or "none open")
    return 0
