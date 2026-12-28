#!/usr/bin/env python3
"""Land proof runs, in this machine's sibling clones, on a commit no other machine can fetch.

Land's Acceptance and sprint-hook logs name the commit each run tested. A run counts here when
that commit is on no remote-tracking branch now. A pushed commit stays on one: its branch lasts
until the sprint or patch is released, and trunk holds it after. A squash merge breaks that, and
a commit pushed only after its run passes; the land tests, not this, hold the order. Commits git
no longer holds are reported apart.

Usage: python3 tests/scripts/unpushed_proof.py [--days 7]
"""

import argparse
import hashlib
import os
import re
import subprocess
import time
from pathlib import Path

LOGS = ("*-acceptance.log", "sprint-*-sprint-hook.log")
HEAD = re.compile(r"^xp-hook-head: ([0-9a-f]{40})$", re.M)


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True
    ).stdout.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=float, default=7)
    since = time.time() - parser.parse_args().days * 86400
    unpushed = total = gone = 0
    for xp in sorted(Path("..").glob("*/.xp")):
        root = xp.parent
        common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if not common:
            continue
        key = hashlib.sha256(os.path.realpath(common).encode()).hexdigest()[:12]
        logs = Path.home() / ".xp/data" / key / "logs"
        recent = [p for name in LOGS for p in logs.glob(name) if p.stat().st_mtime >= since]
        heads = [head for path in recent for head in HEAD.findall(path.read_text())]
        if not heads:
            continue
        pushed = set(git(root, "rev-list", "--remotes").split())
        missing = [head for head in heads if head not in pushed]
        lost = sum(not git(root, "rev-parse", "-q", "--verify", f"{h}^{{commit}}") for h in missing)
        here = len(missing) - lost
        print(f"{root.name}: {here} of {len(heads)} runs, {lost} commits gone")
        unpushed, total, gone = unpushed + here, total + len(heads), gone + lost
    if not total:
        print("no land proof runs in the window; nothing measured")
        return 1
    print(f"distance={unpushed} of {total} land proof runs on an unpushed commit; {gone} unknown")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
