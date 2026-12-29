"""xp.py computes its imports, so task inputs include the whole plugin tree."""

import ast
import json
import os
from pathlib import Path

import pytest


def local_dependencies(files):
    modules = {path.stem: path for path in files}
    edges = {}
    for path in files:
        names = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add(node.module or "")
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if any(isinstance(t, ast.Name) and t.id == "pytest_plugins" for t in targets):
                    plugins = ast.literal_eval(node.value)
                    if isinstance(plugins, str):
                        plugins = [plugins]
                    if not isinstance(plugins, (list, tuple)) or not all(
                        isinstance(name, str) for name in plugins
                    ):
                        raise ValueError(f"{path}: pytest_plugins must be literal module names")
                    names.update(plugins)
        edges[path] = {modules[name] for name in names if name in modules}
    return edges


def closure(path, edges):
    seen = set()
    pending = [path]
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(edges[current])
    return sorted(str(p) for p in seen)


class Partition:
    def __init__(self):
        self.quick = set()
        self.late = set()

    def pytest_deselected(self, items):
        self.quick.update(item.path.resolve() for item in items)

    def pytest_collection_finish(self, session):
        self.late.update(item.path.resolve() for item in session.items)


def collect_partition():
    partition = Partition()
    status = pytest.main(["--collect-only", "-q", "-k", "post_merge"], plugins=[partition])
    if status != 0 and not (status == 5 and partition.quick and not partition.late):
        raise RuntimeError(f"pytest collection failed: {status}")
    if not partition.quick and not partition.late:
        raise ValueError("pytest collected no tests")
    return partition


def main():
    files = sorted(Path("tests").glob("test_*.py"))
    edges = local_dependencies(files)
    partition = collect_partition()
    if missed := (partition.quick | partition.late) - {path.resolve() for path in files}:
        raise ValueError(f"no task would run {sorted(map(str, missed))}; use tests/test_*.py")
    tasks = {}
    for path in files:
        name = path.stem.removeprefix("test_")
        quick = path.resolve() in partition.quick
        late = path.resolve() in partition.late
        if not quick and not late:
            raise ValueError(f"{path}: no collected tests")
        inputs = ["$suite", *closure(path, edges)]
        if name == "milestones":
            inputs.append(".xp/milestones.md")
        # post_merge walks build scratch repos and hold a third of the suite's time; they
        # leave the commit set so its hook stays under a minute on a loaded machine (#237).
        halves = [(name, "", quick)]
        if quick and late:
            halves = [
                (name, " -k 'not post_merge'", True),
                (f"{name}:post_merge", " -k post_merge", False),
            ]
        for task_name, selection, commit in halves:
            tasks[task_name] = {
                "run": f"uv run --frozen pytest -q {path}{selection}",
                "inputs": inputs,
                "platforms": ["darwin", "linux"],
                "sets": ["commit"] if commit else [],
            }
    Path(os.environ["PROOF_DECLARATIONS"], "tasks.yaml").write_text(
        json.dumps({"tasks": tasks}, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
