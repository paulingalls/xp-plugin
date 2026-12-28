import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import xp
from test_land import commit, fake_gh, git, make_project
from test_retro import released, result
from test_retro_filing import state
from test_sprint import merge_on_trunk
from test_story import FAKE
from xpcore import hooks, retro, shared

pytest_plugins = ["test_retro_filing", "test_sprint"]


def test_live_issue_snapshot(publishing):
    root, _, _, store, home = publishing
    issues = [
        {
            "number": n,
            "labels": [{"name": ("bug", "debt", "lesson")[n % 3]}],
            "title": f"Evidence-{n:03}",
            "state": "CLOSED",
            "stateReason": "COMPLETED" if n % 2 else "NOT_PLANNED",
            "closedAt": f"2026-11-{1 + n // 24:02}T{n % 24:02}:00:00Z",
        }
        for n in range(1, 81)
    ]
    # Creation order differs from closure order; the last page has an open issue.
    issues = issues[::2] + issues[1::2]
    issues += [
        {
            "number": 100,
            "labels": [{"name": "bug"}, {"name": "lesson"}],
            "title": "Still open",
            "state": "OPEN",
            "stateReason": None,
            "closedAt": None,
        }
    ]
    issues.append(
        {
            "number": 101,
            "title": "Unrelated chore",
            "labels": [{"name": "chore"}],
            "state": "OPEN",
            "stateReason": None,
            "closedAt": None,
        }
    )
    s = state(publishing)
    s["pages"] = [
        {"data": {"repository": {"issues": {"nodes": nodes}}}}
        for nodes in (issues[:30], issues[30:])
    ]
    store.write_text(json.dumps(s))
    assert xp.main(["retro", "1"]) == 0
    prompt = (home / "retro-prompt").read_text()
    assert prompt.count("#100 Still open") == 1
    assert "Unrelated chore" not in prompt
    assert "[bug, lesson]" in prompt
    for n in range(1, 81):
        if n % 3 == 2 or n >= 6:
            assert prompt.count(f"#{n} Evidence-{n:03}") == 1
        else:
            assert f"Evidence-{n:03}" not in prompt
    assert "CLOSED" in prompt and "COMPLETED" in prompt and "NOT_PLANNED" in prompt
    calls = [args for args, _ in state(publishing)["calls"]]
    assert [
        "repo",
        "view",
        git(root, "remote", "get-url", "origin"),
        "--json",
        "nameWithOwner",
    ] in calls
    query = next(c for c in calls if c[:2] == ["api", "graphql"])
    assert "--paginate" in query and "--slurp" in query
    rendered = " ".join(query)
    for field in (
        "repository(",
        "$endCursor",
        "after:",
        "stateReason",
        "closedAt",
        "labels(first:100)",
        "hasNextPage",
        "endCursor",
        'labels:["bug","debt","lesson"]',
        "owner=owner",
        "name=project",
    ):
        assert field in rendered
    assert "search(" not in rendered


def test_snapshot_failure_stops_seat(publishing, monkeypatch, capsys):
    _, _, folder, _, home = publishing
    monkeypatch.setenv("GH_FAIL", "1")
    assert xp.main(["retro", "1"]) == 1
    assert "issue snapshot lookup failed" in capsys.readouterr().err
    assert not (home / "retro-prompt").exists()
    assert not (folder / "retro.md").exists()
    assert not retro.ledger_path().exists()


@pytest.mark.parametrize("setting", ["off", ""])
def test_local_mode_has_no_github_calls(publishing, monkeypatch, setting):
    root, _, _, _, _ = publishing
    config = root / ".xp/config.yml"
    config.write_text(
        config.read_text().replace("github_issues: on", "github_issues: off" if setting else "")
    )
    result(monkeypatch)
    assert xp.main(["retro", "1"]) == 0
    assert "[proposed] A lesson" in retro.ledger_path().read_text()
    assert "; #" not in retro.ledger_path().read_text()
    monkeypatch.setenv("RETRO_RESULT", '{"sightings":[],"proposals":[]}')
    assert xp.main(["retro", "1"]) == 0
    assert not retro.ledger_path().read_text()
    assert not state(publishing)["calls"]


def test_hook_head_uses_cwd_before_process(tmp_path, monkeypatch, fake_retro):
    root, _, _ = released(tmp_path, monkeypatch)
    config = root / ".xp/config.yml"
    config.write_text(config.read_text() + "\nlifecycle_command: true\n")
    work = tmp_path / "work"
    git(root, "worktree", "add", "-qb", "hook-work", str(work))
    head = commit(work, {"work": "different"}, "worktree head")
    assert head != git(root, "rev-parse", "HEAD")
    assert (
        hooks.run_acceptance(
            "git commit --allow-empty -qm advanced; printf '$ nested one\\n$ nested two\\n'; "
            "printf FINAL_WITHOUT_NEWLINE; exit 23",
            work,
            "1-sprint-close",
        )
        == 23
    )
    lines = hooks.log_path("1-sprint-close").read_text().splitlines()
    assert lines[0].startswith("$ ")
    assert lines[1] == f"xp-hook-head: {head}"
    assert lines[-2:] == ["FINAL_WITHOUT_NEWLINE", "xp-hook-exit: 23"]
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    summary = prompt.split("1-sprint-close.log: ", 1)[1].split("\n\n", 1)[0]
    assert summary.count("; head ") == 1
    assert f"exit 23; head {head}" in summary
    assert "$ nested one\n$ nested two" in summary
    assert "FINAL_WITHOUT_NEWLINE" in prompt


def test_unborn_hook_head(tmp_path, monkeypatch, fake_retro):
    root, _, _ = released(tmp_path, monkeypatch)
    config = root / ".xp/config.yml"
    config.write_text(config.read_text() + "\nlifecycle_command: true\n")
    unborn = tmp_path / "unborn"
    git(root, "init", "-q", str(unborn))
    assert hooks.run_acceptance("echo UNBORN_RAN; exit 23", unborn, "1-sprint-close") == 23
    assert hooks.log_path("1-sprint-close").read_text().splitlines()[1] == "xp-hook-head: none"
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    assert "exit 23; head none" in prompt and "UNBORN_RAN" in prompt


def test_fixed_hook_red_evidence(repo, tmp_path, monkeypatch, fake_retro):
    root, data, _ = repo
    fake_gh(tmp_path, monkeypatch)
    commit(
        root,
        {
            ".githooks/sprint": "#!/bin/sh\n"
            "printf '$ nested one\\n$ nested two\\n'\n"
            "if test -f fixed; then echo GREEN_ONLY; exit 0; fi\n"
            "echo EARLY_SENTINEL\ni=1; while test $i -le 25; do echo failure-$i; i=$((i+1)); done\n"
            "exit 23\n"
        },
        "failing hook",
    )
    with pytest.raises(SystemExit):
        xp.main(["sprint", "land", "1"])
    red = git(root, "rev-parse", "HEAD")
    with pytest.raises(SystemExit):
        xp.main(["sprint", "land", "1"])
    git(root, "switch", "-q", "main")
    commit(root, {"peer": "work"}, "peer subject excluded")
    git(root, "push", "-q", "origin", "main")
    git(root, "switch", "-q", "sprint-1")
    git(root, "merge", "-q", "--no-ff", "main", "-m", "integrated real trunk")
    fix = commit(root, {"fixed": "yes"}, "repair unique failing test")
    assert xp.main(["sprint", "land", "1"]) == 0
    log = (data / "logs/sprint-1-sprint-hook.log").read_text()
    heads = [line.split(": ")[1] for line in log.splitlines() if line.startswith("xp-hook-head:")]
    assert heads == [red, red, fix]
    assert git(root, "ls-remote", "origin", "sprint-1").split()[0] == fix
    merge_on_trunk(root)
    assert xp.main(["sprint", "post-merge", "1"]) == 0
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    assert [line for line in prompt.splitlines() if "; head " in line] == [
        f"sprint-1-sprint-hook.log: exit 23; head {heads[0]}",
        f"exit 23; head {heads[1]}",
        f"exit 0; head {heads[2]}",
    ]
    assert "commits between unavailable" not in prompt
    assert "\n".join(f"failure-{i}" for i in range(6, 26)) in prompt
    assert "failure-5\n" not in prompt
    assert "EARLY_SENTINEL" not in prompt and "GREEN_ONLY" not in prompt
    assert f"{git(root, 'rev-parse', '--short', fix)} repair unique failing test" in prompt
    assert "\nno commit between " not in prompt
    evidence = prompt.split("sprint-1-sprint-hook.log:")[1]
    assert "integrated real trunk" in evidence and "peer subject excluded" not in evidence


@pytest.mark.parametrize("target", ["unchanged", "advanced", "merged"])
def test_hook_retry_without_project_commit(repo, tmp_path, monkeypatch, fake_retro, target):
    root, data, _ = repo
    fake_gh(tmp_path, monkeypatch)
    marker = tmp_path / "allow"
    commit(
        root,
        {".githooks/sprint": f"#!/bin/sh\ngit rev-parse HEAD\ntest -f {marker}\n"},
        "flaky hook",
    )
    for key in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(key, "2026-12-01T00:00:00+0000")
    with pytest.raises(SystemExit):
        xp.main(["sprint", "land", "1"])
    marker.touch()
    if target != "unchanged":
        git(root, "switch", "-q", "main")
        commit(root, {"trunk-only": "advance"}, "trunk-only change")
        git(root, "push", "-q", "origin", "main")
        git(root, "switch", "-q", "sprint-1")
        if target == "merged":
            git(root, "merge", "-q", "--no-edit", "main")
        for key in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            monkeypatch.setenv(key, "2026-12-02T00:00:00+0000")
    assert xp.main(["sprint", "land", "1"]) == 0
    lines = (data / "logs/sprint-1-sprint-hook.log").read_text().splitlines()
    heads = [line.split(": ")[1] for line in lines if line.startswith("xp-hook-head:")]
    assert len(heads) == 2 and (heads[0] == heads[1]) == (target == "unchanged")
    merge_on_trunk(root)
    assert xp.main(["sprint", "post-merge", "1"]) == 0
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    evidence = prompt.split("sprint-1-sprint-hook.log:")[1]
    assert ("\nno commit between " in evidence) == (target == "unchanged")
    if target != "unchanged":
        assert "Merge" in evidence
    assert "trunk-only change" not in evidence


@pytest.mark.parametrize(
    "content", ["", "$ old red\nlegacy failure\nxp-hook-exit: 23\n$ old green\nxp-hook-exit: 0\n"]
)
def test_hook_without_recorded_run(tmp_path, monkeypatch, fake_retro, content):
    _, _, _ = released(tmp_path, monkeypatch)
    hooks.log_path("sprint-1-sprint-hook").write_text(content)
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    assert "sprint-1-sprint-hook.log: no recorded run" in prompt
    assert "; head " not in prompt and "legacy failure" not in prompt
    assert "commits between unavailable" not in prompt
    assert "\nno commit between " not in prompt
    assert "slate-review.md: absent" in prompt


@pytest.mark.parametrize(
    "commands",
    [
        (None, None, None),
        ("", "", ""),
        ("true", None, None),
        (None, "true", None),
        (None, None, "true"),
    ],
)
def test_selected_artifacts_and_statuses(tmp_path, monkeypatch, fake_retro, commands):
    root, data, folder = released(tmp_path, monkeypatch)
    config = root / ".xp/config.yml"
    keys = ("lifecycle_command", "worktree_setup", "worktree_teardown")
    config.write_text(
        config.read_text()
        + "".join(
            f"\n{key}: {value}\n"
            for key, value in zip(keys, commands, strict=True)
            if value is not None
        )
    )
    owner = shared.owner()
    git(root, "remote", "remove", "origin")
    (data / "plan.md").write_text(
        "## Sprint 1 — retro\n#### story-a — a [done]\n"
        "Files: a\nAcceptance: true\n## Sprint 2 — other\n#### story-b — b [done]\n"
    )
    story = data / "stories/story-a"
    story.mkdir(parents=True)
    for directory, names in (
        (story, ["plan-review.md", "review-1.md", "review-2.md", "handback.md"]),
        (
            folder,
            [
                "slate-review.md",
                "review-1.design.md",
                "review-2.security.md",
                "triage-2.security.md",
                "handback-1.md",
            ],
        ),
    ):
        for name in names:
            (directory / name).write_text(f"Evidence {name}")
    (data / "session.md").write_text("Session evidence")
    logs = data / "logs"
    logs.mkdir()
    head = git(root, "rev-parse", "HEAD")
    (logs / "story-a-acceptance.log").write_text(
        f"$ command\nxp-hook-head: {head}\nPRIVATE OUTPUT\n"
    )
    (logs / "story-b-acceptance.log").write_text("$ UNRELATED\n")
    (logs / "story-a-b-acceptance.log").write_text("PREFIX NEIGHBOR\n")
    ledger = data / "lessons.md"
    seed = "# preserved\n- Lessons remain project context.\n" + "".join(
        f"- L{i} [{status}] Lesson {i} (seen: prior:0) -> #issue disposition\n"
        for i, status in enumerate(("sighting", "proposed", "applied", "dropped"), 1)
    )
    ledger.write_text(seed)
    monkeypatch.setenv(
        "RETRO_RESULT",
        json.dumps(
            {
                "sightings": [{"lesson": f"L{i}"} for i in range(1, 5)],
                "proposals": [
                    {
                        "lessons": ["L1", "L3", "L4"],
                        "text": "Replace the rule",
                        "why": {"sightings": "S", "cost": "C", "form": "F"},
                    }
                ],
            }
        ),
    )
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    for evidence in (
        "stories/story-a/plan-review.md:",
        "Evidence plan-review.md",
        "Evidence review-2.md",
        "Evidence handback.md",
        "Evidence review-1.design.md",
        "Evidence handback-1.md",
        "Evidence slate-review.md",
        "Evidence triage-2.security.md",
        "Session evidence",
        f"story-a-acceptance.log: exit unknown; head {head}",
    ):
        assert evidence in prompt
    assert "sprint-1-sprint-hook.log: absent" in prompt
    for command, names in zip(
        commands,
        (
            ("1-sprint-open", "1-sprint-close", "story-a-story-close"),
            ("story-a-worktree-setup", "story-a-land-setup"),
            ("story-a-worktree-teardown",),
        ),
        strict=True,
    ):
        for name in names:
            if command:
                assert f"{name}.log: absent" in prompt
            else:
                assert f"{name}.log" not in prompt
    assert "UNRELATED" not in prompt and "PRIVATE OUTPUT" not in prompt
    assert "story-a-b-acceptance" not in prompt and "PREFIX NEIGHBOR" not in prompt
    assert "story-b-acceptance" not in prompt
    updated = ledger.read_text()
    expected = seed.replace("prior:0)", f"prior:0, {owner}:1)")
    expected = expected.replace("- L1 [sighting]", "- L1 [proposed]")
    expected = expected.replace(
        f"Lesson 1 (seen: prior:0, {owner}:1) -> #issue disposition",
        f"Lesson 1 (seen: prior:0, {owner}:1) -> #issue disposition; "
        "proposal: Replace the rule; sightings: S; cost: C; form: F",
    )
    expected = expected.replace(f"Lesson 3 (seen: prior:0, {owner}:1)", "Lesson 3 (seen: prior:0)")
    expected += (
        f"- L5 [proposed] Replacement for L3: Lesson 3 (seen: {owner}:1) -> "
        "proposal: Replace the rule; sightings: S; cost: C; form: F\n"
    )
    assert updated == expected
    ledger.write_text(seed)
    monkeypatch.setenv("RETRO_RESULT", '{"sightings":[{"lesson":"L3"}],"proposals":[]}')
    assert xp.main(["retro", "1"]) == 0
    replacement = ledger.read_text()
    assert replacement == seed + (
        f"- L5 [sighting] Replacement for L3: Lesson 3 (seen: {owner}:1) -> not proposed\n"
    )
    assert xp.main(["retro", "1"]) == 0
    assert ledger.read_text() == replacement
    ledger.write_text(replacement.replace("- L5 [sighting]", "- L5 [applied]"))
    assert xp.main(["retro", "1"]) == 0
    assert ledger.read_text().endswith(
        f"- L6 [sighting] Replacement for L3: Lesson 3 (seen: {owner}:1) -> not proposed\n"
    )


def test_hook_slot_rename_reaches_retro(tmp_path, monkeypatch, fake_retro):
    plugin = tmp_path / "plugin"
    shutil.copytree(
        Path(hooks.__file__).parents[2], plugin, ignore=shutil.ignore_patterns("__pycache__")
    )
    source = plugin / "scripts/xpcore/hooks.py"
    text = source.read_text()
    templates = (
        "{id}-sprint-open",
        "{id}-sprint-close",
        "sprint-{id}-sprint-hook",
        "{id}-worktree-setup",
        "{id}-land-setup",
        "{id}-acceptance",
        "{id}-story-close",
        "{id}-worktree-teardown",
    )
    for index, template in enumerate(templates):
        assert f'"{template}"' in text
        text = text.replace(f'"{template}"', f'"{{id}}-renamed-{index}"')
    source.write_text(text)
    root, data = make_project(
        tmp_path,
        monkeypatch,
        config=(
            "versioning: off\ngithub_issues: off\nlifecycle_command: true\n"
            "worktree_setup: true\nworktree_teardown: true\n"
            "roles:\n  executor: claude/s\n  reviewer: claude/s\n"
        ),
    )
    fake_gh(tmp_path, monkeypatch)
    harness = tmp_path / "bin/claude"
    harness.write_text(f"#!{sys.executable}\n{FAKE}")
    harness.chmod(0o755)
    (data / "plan.md").write_text(
        "## Sprint 1 — s\n#### story-001 — widget [planned]\nFiles: feature.txt\nAcceptance: true\n"
    )
    commit(root, {".githooks/sprint": "#!/bin/sh\nexit 0\n"}, "hook")
    (root / ".githooks/sprint").chmod(0o755)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "executable hook")
    git(root, "push", "-q", "origin", "main")
    git(root, "switch", "-qc", "sprint-1")

    def cli(*args):
        proc = subprocess.run(
            [sys.executable, str(plugin / "scripts/xp.py"), *args],
            cwd=root,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr

    cli("sprint", "open", "1")
    cli("story", "story-001")
    cli("story", "land", "story-001")
    cli("sprint", "land", "1")
    git(root, "switch", "-q", "main")
    commit(root, {"trunk.txt": "new tree\n"}, "advance trunk")
    merge_on_trunk(root)
    harness.write_text((tmp_path / "retro-bin/claude").read_text())
    cli("sprint", "post-merge", "1")
    expected = (
        "1-renamed-0",
        "1-renamed-1",
        "1-renamed-2",
        "story-001-renamed-3",
        "story-001-renamed-4",
        "story-001-renamed-5",
        "story-001-renamed-6",
        "story-001-renamed-7",
    )
    prompt = (fake_retro / "retro-prompt").read_text()
    positions = []
    for name in expected:
        assert (data / "logs" / f"{name}.log").is_file(), name
        positions.append(prompt.index(f"{name}.log: exit 0; head "))
    assert positions == sorted(positions)
    suite = prompt[positions[2] : positions[3]]
    assert suite.count("exit 0; head ") == 2
    for template in templates:
        identity = "1" if template in templates[:3] else "story-001"
        old = template.format(id=identity)
        assert f"{old}.log" not in prompt
        assert not (data / "logs" / f"{old}.log").exists()
