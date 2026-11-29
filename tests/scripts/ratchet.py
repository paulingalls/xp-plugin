#!/usr/bin/env python3
"""The size wall for this repo: shipped Python under the cap.

Usage: python3 tests/scripts/ratchet.py [--root PATH]
Exit 1 when the cap is crossed; the sprint hook runs it.
"""

import argparse
import sys
from pathlib import Path

SHIPPED_CAP = 4000


def count(paths) -> int:
    return sum(len(p.read_text().splitlines()) for p in paths)


def measure(root: Path) -> int:
    return count(p for p in (root / "plugins" / "xp-plugin").rglob("*.py"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    root = Path(parser.parse_args().root)
    shipped = measure(root)
    print(f"shipped {shipped:>6}  cap {SHIPPED_CAP}")
    if shipped > SHIPPED_CAP:
        print(
            f"refused: shipped Python is {shipped - SHIPPED_CAP} lines over the cap; delete",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
