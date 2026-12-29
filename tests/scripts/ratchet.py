#!/usr/bin/env python3
"""The size wall for this repo: shipped Python under the cap, comments and docstrings aside.

Usage: python3 tests/scripts/ratchet.py [--root PATH]
Exit 1 when the cap is crossed; the sprint hook runs it.
"""

import argparse
import ast
import io
import sys
import tokenize
from pathlib import Path

SHIPPED_CAP = 4000


def prose_lines(source: str) -> int:
    """Not counted, so deleting a why never buys room for code (#334)."""
    lines = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT and token.line.lstrip().startswith("#"):
            lines.add(token.start[0])
    documented = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, documented) and ast.get_docstring(node, clean=False) is not None:
            lines.update(range(node.body[0].lineno, node.body[0].end_lineno + 1))
    return len(lines)


def measure(root: Path) -> tuple[int, int]:
    sources = [p.read_text() for p in (root / "plugins" / "xp-plugin").rglob("*.py")]
    prose = sum(map(prose_lines, sources))
    return sum(len(s.splitlines()) for s in sources) - prose, prose


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    root = Path(parser.parse_args().root)
    shipped, prose = measure(root)
    print(f"shipped {shipped:>6}  cap {SHIPPED_CAP}  comments and docstrings {prose}, not counted")
    if shipped > SHIPPED_CAP:
        print(
            f"refused: shipped Python is {shipped - SHIPPED_CAP} lines over the cap; delete",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
