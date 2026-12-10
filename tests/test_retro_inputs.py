import json

import pytest
import xp
from test_land import commit, fake_gh, git
from test_retro import released, result
from test_retro_filing import state
from test_sprint import merge_on_trunk
from xpcore import gitx, hooks, retro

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
    work = tmp_path / "work"
    git(root, "worktree", "add", "-qb", "hook-work", str(work))
    head = commit(work, {"work": "different"}, "worktree head")
    assert head != git(root, "rev-parse", "HEAD")
    assert (
        hooks.run_acceptance(
            "git commit --allow-empty -qm advanced; printf FINAL_WITHOUT_NEWLINE; exit 23",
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
    assert f"exit 23; head {head}" in prompt
    assert "FINAL_WITHOUT_NEWLINE" in prompt


def test_unborn_hook_head(tmp_path, monkeypatch, fake_retro):
    root, _, _ = released(tmp_path, monkeypatch)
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
            "if test -f fixed; then echo GREEN_ONLY; exit 0; fi\n"
            "echo EARLY_SENTINEL\ni=1; while test $i -le 25; do echo failure-$i; i=$((i+1)); done\n"
            "exit 23\n"
        },
        "failing hook",
    )
    branch = git(root, "rev-parse", "HEAD")
    with pytest.raises(SystemExit):
        xp.main(["sprint", "land", "1"])
    with pytest.raises(SystemExit):
        xp.main(["sprint", "land", "1"])
    fix = commit(root, {"fixed": "yes"}, "repair unique failing test")
    assert xp.main(["sprint", "land", "1"]) == 0
    log = (data / "logs/sprint-1-sprint-hook.log").read_text()
    heads = [line.split(": ")[1] for line in log.splitlines() if line.startswith("xp-hook-head:")]
    assert len(heads) == 3
    for head, parent in zip(heads, (branch, branch, fix), strict=True):
        assert gitx.is_probe(head, cwd=root)
        assert git(root, "rev-parse", head + "^1") == parent
        assert len(git(root, "show", "-s", "--format=%P", head).split()) == 2
    merge_on_trunk(root)
    assert xp.main(["sprint", "post-merge", "1"]) == 0
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    assert f"exit 23; head {heads[0]}" in prompt
    assert "\n".join(f"failure-{i}" for i in range(6, 26)) in prompt
    assert "failure-5\n" not in prompt
    assert "EARLY_SENTINEL" not in prompt and "GREEN_ONLY" not in prompt
    assert f"{git(root, 'rev-parse', '--short', fix)} repair unique failing test" in prompt
    assert "\nno commit between " not in prompt
    assert not any(line.endswith(f" {gitx.PROBE}") for line in prompt.splitlines())


# "merged" is the refusal's own advice: merge the target in, then land again.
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
    assert "\nno commit between " in prompt
    assert "trunk-only change" not in prompt


def test_legacy_hook_heads(tmp_path, monkeypatch, fake_retro):
    _, _, _ = released(tmp_path, monkeypatch)
    hooks.log_path("1-sprint-close").write_text(
        "$ old red\nlegacy failure\nxp-hook-exit: 23\n$ old green\nxp-hook-exit: 0\n"
    )
    assert xp.main(["retro", "1"]) == 0
    prompt = (fake_retro / "retro-prompt").read_text()
    assert "exit 23; head unrecorded" in prompt
    assert "exit 0; head unrecorded" in prompt
    assert prompt.index("exit 23;") < prompt.index("exit 0;")
    assert "legacy failure" in prompt
    assert "\nno commit between " not in prompt
    assert "slate-review.md: absent" in prompt
