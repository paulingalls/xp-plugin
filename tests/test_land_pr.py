import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import xp
from test_land import (
    commit,
    fake_gh,
    free_patch,
    git,
    make_project,
    manifest,
    ns,
    proof_check,
    setup_command,
)
from test_land import story as story
from test_sprint import repo as repo
from xpcore import cards, land, launch

URL = "https://example.test/pull/232"


def run_land(root):
    return subprocess.run(
        [sys.executable, xp.__file__, "free", "land", "fix"],
        cwd=root,
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize("repair", [False, True])
def test_land_again_edits_the_open_pr_instead_of_creating(tmp_path, monkeypatch, repair):
    gh = fake_gh(tmp_path, monkeypatch)
    red = tmp_path / "external-red"
    red.touch()
    acceptance = f"test ! -f {red}"
    root, data, wt = free_patch(
        tmp_path,
        monkeypatch,
        acceptance=acceptance,
        files={**manifest("1.1.1"), "collision": "patch\n"},
    )
    folder = data / "stories" / "free-fix"
    folder.mkdir(parents=True)
    folder.joinpath("review-1.md").write_text(f"reviewed: {git(wt, 'rev-parse', 'HEAD')}\n")
    commit(root, {"target-one": "one\n"}, "target moved")
    git(root, "push", "-q", "origin", "main")
    refused = run_land(root)
    assert refused.returncode == 2 and "Acceptance exited 1" in refused.stderr
    assert git(wt, "ls-remote", "origin", "free-fix-x").split()[0] == git(wt, "rev-parse", "HEAD")
    assert not gh.exists()
    red.unlink()
    commit(root, {"target-two": "two\n"}, "target moved again")
    git(root, "push", "-q", "origin", "main")
    if repair:
        commit(wt, {"repair": "fixed\n"}, "actual repair")
    pushes = tmp_path / "pushes"
    hook = root / ".git" / "hooks" / "pre-push"
    hook.write_text(f"#!/bin/sh\necho push >> {pushes}\n")
    hook.chmod(0o755)
    first = run_land(root)
    assert first.returncode == 0, first.stderr
    assert gh.read_text().count("pr create") == 1
    assert ("unreviewed:" in gh.read_text()) == bool(repair)
    assert pushes.read_text() == "push\n"
    if repair:
        return
    # The remote, not a stale tracking ref, is the transport authority.
    git(wt, "update-ref", "refs/remotes/origin/free-fix-x", "HEAD^")
    unchanged = run_land(root)
    assert unchanged.returncode == 0, unchanged.stderr
    assert pushes.read_text() == "push\n"

    (data / "plan.md").write_text("#### free-fix — g   [in-progress]\nAcceptance: python3 -c 1\n")
    (data / "stories" / "free-fix").mkdir(parents=True, exist_ok=True)
    (data / "stories" / "free-fix" / "review-2.md").write_text(
        f"reviewed: {git(wt, 'rev-parse', 'HEAD')}\n"
    )
    commit(root, {"collision": "trunk\n"}, "target conflict")
    git(root, "push", "-q", "origin", "main")
    git(wt, "fetch", "origin", "main")
    assert git(wt, "merge", "--no-ff", "origin/main", check=False) != 0
    commit(wt, {"collision": "resolved\n"}, "resolve target conflict")
    (tmp_path / "gh-view.json").write_text(json.dumps({"state": "OPEN", "url": URL}))
    gh.unlink()

    second = run_land(root)
    assert second.returncode == 0, second.stderr
    calls = gh.read_text()
    assert "pr view free-fix-x --json state,url" in calls
    assert "pr create" not in calls
    edit = next(line for line in calls.splitlines() if line.startswith("pr edit"))
    assert edit.startswith(f"pr edit {URL} --title g --body ")
    assert "review-2.md" in calls and "unreviewed:" in calls
    assert URL in second.stdout
    assert "after it merges, run `xp.py free post-merge free-fix`" in second.stdout
    assert git(root, "ls-remote", "origin", "free-fix-x").split()[0] == git(wt, "rev-parse", "HEAD")


def test_merged_pr_is_not_edited_a_new_one_is_created(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    (tmp_path / "gh-view.json").write_text(json.dumps({"state": "MERGED", "url": URL}))
    free_patch(tmp_path, monkeypatch)
    assert land.cmd_free_land(ns("fix")) == 0
    calls = gh.read_text()
    assert calls.count("pr create --base main --head free-fix-x --title f --body") == 1
    assert "pr edit" not in calls
    assert "after it merges, run" in capsys.readouterr().out


@pytest.mark.parametrize("kind", ["story", "free"])
def test_land_redirected_output_runs_setup_push_then_acceptance(
    tmp_path, monkeypatch, request, kind
):
    fake_gh(tmp_path, monkeypatch)
    if kind == "story":
        root, data, wt, _ = request.getfixturevalue("story")
        target, branch, identifier = "sprint-001", "story-001-thing", "story-001"
    else:
        root, data, wt = free_patch(tmp_path, monkeypatch)
        target, branch, identifier = "main", "free-fix-x", "fix"
    trace, setup = data / "order", data / "setup"
    setup_command(root, setup)
    proof = proof_check(data / "proof", setup, branch, target)
    proof += (
        f"assert Path({str(trace)!r}).read_text() == 'setup\\npush\\n'\n"
        "print('acceptance-marker', flush=True)\n"
    )
    commit(wt, {"check.py": proof}, "proof checks push marker")
    if kind == "free":
        (data / "plan.md").write_text(
            "#### free-fix — f   [in-progress]\nAcceptance: python3 check.py\n"
        )
    script = root / "setup.py"
    script.write_text(
        script.read_text()
        + "assert Path('merged.txt').read_text() == 'ok\\n'\n"
        + f"Path({str(trace)!r}).write_text('setup\\n')\nprint('setup-marker', flush=True)\n"
    )
    commit(root, {"merged.txt": "ok\n"}, "setup checks merged content")
    if kind == "free":
        git(root, "push", "-q", "origin", "main")
    hook = root / ".git" / "hooks" / "pre-push"
    hook.write_text(
        f'#!/bin/sh\n[ "$(sed -n \'3p\' {setup})" = "$(git rev-parse HEAD)" ] || exit 1\n'
        f"echo push >> {trace}\necho pre-push-marker >&2\n"
    )
    hook.chmod(0o755)
    env = os.environ.copy()
    env.pop("PYTHONUNBUFFERED", None)
    path = tmp_path / "land.log"
    with path.open("w") as log:
        proc = subprocess.run(
            [sys.executable, str(Path(xp.__file__).resolve()), kind, "land", identifier],
            cwd=root,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    output = path.read_text()
    assert proc.returncode == 0, output
    for marker in ("setup-marker", "pre-push-marker", "acceptance-marker"):
        assert output.count(marker) == 1, output
    assert (
        output.index("setup-marker")
        < output.index("pre-push-marker")
        < output.index("acceptance-marker")
    ), output


def test_free_patch_lands_by_pr_then_tags_after_the_merge(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, data, wt = free_patch(tmp_path, monkeypatch)
    (data / "stories" / "free-fix").mkdir(parents=True)
    (data / "stories" / "free-fix" / "review-1.md").write_text("ok\n")
    assert land.cmd_free_land(ns("fix")) == 0
    called = gh.read_text()
    assert "pr create --base main --head free-fix-x --title f --body free-fix: f" in called
    assert "review-1.md" in called and "--fill" not in called
    assert git(root, "ls-remote", "origin", "free-fix-x")
    with pytest.raises(SystemExit):
        land.cmd_free_post_merge(ns("fix"))
    assert "is not merged into main" in capsys.readouterr().err
    git(root, "merge", "-q", "--no-ff", "free-fix-x", "-m", "PR")
    git(root, "push", "-q", "origin", "main")
    assert land.cmd_free_post_merge(ns("fix")) == 0
    assert git(root, "cat-file", "-t", "v1.1.1") == "tag"
    assert cards.find_card("free-fix").status == "done" and not wt.exists()


@pytest.mark.parametrize("kind", ["story", "free", "sprint"])
def test_a_refused_push_shows_the_hook_output_that_names_the_red(
    tmp_path, monkeypatch, capfd, request, kind
):
    gh = fake_gh(tmp_path, monkeypatch)
    if kind == "sprint":
        root, data = make_project(tmp_path, monkeypatch, config="trunk: main\nversioning: off\n")
        (data / "plan.md").write_text("## Sprint 1 — s\n")
        git(root, "switch", "-qc", "sprint-1")
        wt, target, branch, identifier = root, "main", "sprint-1", "1"
        commit(root, {"own": "work"}, "sprint work")
    elif kind == "story":
        root, data, wt, _ = request.getfixturevalue("story")
        target, branch, identifier = "sprint-001", "story-001-thing", "story-001"
    else:
        root, data, wt = free_patch(tmp_path, monkeypatch)
        target, branch, identifier = "main", "free-fix-x", "fix"
    trace = data / "acceptance"
    commit(
        wt,
        {"check.py": f"from pathlib import Path\nPath({str(trace)!r}).touch()\n"},
        "proof sentinel",
    )
    if kind == "free":
        (data / "plan.md").write_text(
            "#### free-fix — f   [in-progress]\nAcceptance: python3 check.py\n"
        )
    if kind == "sprint":
        hook = root / ".githooks/sprint"
        hook.parent.mkdir()
        hook.write_text(f"#!/bin/sh\ntouch {trace}\n")
        hook.chmod(0o755)
        commit(root, {}, "sprint proof")
        git(root, "switch", "-q", "main")
    before = commit(root, {"merged.txt": "ok\n"}, "target moved")
    git(wt, "push", "-q", "origin", branch)
    origin = git(wt, "ls-remote", "origin", branch)
    if kind in ("free", "sprint"):
        git(root, "push", "-q", "origin", "main")
    if kind == "sprint":
        git(root, "switch", "-q", branch)
    hook = root / ".git" / "hooks" / "pre-push"
    hook.write_text("#!/bin/sh\necho 'typecheck: 1 error in pacing.py' >&2\nexit 1\n")
    hook.chmod(0o755)
    with pytest.raises(SystemExit):
        xp.main([kind, "land", identifier])
    assert "typecheck: 1 error in pacing.py" in capfd.readouterr().err
    assert git(root, "rev-parse", target) == before
    assert git(wt, "ls-remote", "origin", branch) == origin
    assert not trace.exists() and not gh.exists() and not (data / "landed.jsonl").exists()
    assert not (data / "sprints/1/land.json").exists()


@pytest.mark.parametrize("ahead", ["origin", "local"])
def test_free_land_integrates_the_fetched_origin_trunk_and_publishes_it(
    tmp_path, monkeypatch, capsys, ahead
):
    gh = fake_gh(tmp_path, monkeypatch)
    trace = tmp_path / "proof"
    setup = tmp_path / "setup"
    files = {
        **manifest("1.1.1"),
        "check.py": proof_check(trace, setup, "free-fix-x", "origin/main"),
    }
    root, data, wt = free_patch(tmp_path, monkeypatch, "python3 check.py", files)
    setup_command(root, setup)
    tip = git(wt, "rev-parse", "HEAD")
    tree = git(wt, "rev-parse", "HEAD^{tree}")
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(tmp_path / "origin.git"), str(other))
    git(other, "config", "user.email", "t@example.com")
    git(other, "config", "user.name", "t")
    commit(other, {"merged.txt": "ok\n"}, "pushed elsewhere")
    git(other, "push", "-q", "origin", "main")
    assert land.cmd_free_land(ns("fix")) == 0
    assert "pr create" in gh.read_text()
    status, branch, probe, tested, parents = trace.read_text().splitlines()
    assert status == "" and branch == "free-fix-x" and probe != tip
    assert setup.read_text().splitlines() == [str(wt), "free-fix-x", probe, tested]
    assert parents == f"{tip} {git(other, 'rev-parse', 'HEAD')}"
    assert tested == (data / "stories" / "free-fix" / "tested_tree").read_text().strip()
    assert tested != tree and git(wt, "status", "--porcelain") == ""
    assert git(wt, "branch", "--show-current") == "free-fix-x"
    assert git(wt, "rev-parse", "HEAD", "HEAD^{tree}").splitlines() == [probe, tested]
    base = git(root, "rev-parse", "origin/main")
    own = {tip, probe}
    if ahead == "local":
        git(root, "merge", "-q", "--no-edit", "origin/main")
        base = commit(root, {"local-peer": "keep"}, "local peer excluded")
        git(wt, "merge", "-q", "--no-ff", "main", "-m", "integrated local trunk")
        own.add(git(wt, "rev-parse", "HEAD"))
    refs = git(root, "rev-parse", "main", "origin/main")
    head = git(wt, "rev-parse", "HEAD")
    assert set(git(wt, "rev-list", f"{base}..HEAD").splitlines()) == own
    assert xp.main(["story", "review", "free-fix", "--dry-run"]) == 0
    dry = capsys.readouterr().out
    prompts = []

    def reviewer(role, prompt, cwd, log_id, **kwargs):
        assert role == "reviewer" and cwd == wt
        prompts.append(prompt)
        (data / "stories/free-fix/review-1.md").write_text("ok\n")
        return subprocess.CompletedProcess([], 0, "", "")

    monkeypatch.setattr(launch, "run_agent", reviewer)
    assert xp.main(["story", "review", "free-fix"]) == 0
    assert f"## Commit range {base}..{head}" in prompts[0]
    expected = git(wt, "log", "--format=%h %s", f"{base}..{head}")
    assert f"### Log\n{expected}\n\n### Files" in prompts[0]
    assert f"would run the reviewer over {base}..{head}" in dry
    assert git(root, "rev-parse", "main", "origin/main") == refs


@pytest.mark.parametrize("kind", ["story", "free"])
def test_land_without_origin_integrates_local_target_and_says_so(
    tmp_path, monkeypatch, capsys, request, kind
):
    gh = fake_gh(tmp_path, monkeypatch)
    if kind == "story":
        root, data, wt, _ = request.getfixturevalue("story")
        target, branch, identifier = "sprint-001", "story-001-thing", "story-001"
    else:
        root, data, wt = free_patch(tmp_path, monkeypatch, acceptance="python3 check.py")
        target, branch, identifier = "main", "free-fix-x", "fix"
    git(root, "remote", "remove", "origin")
    commit(root, {"merged.txt": "ok\n"}, "local target moved")
    commit(
        wt,
        {"check.py": proof_check(data / "proof", branch=branch, target=target)},
        "attached proof",
    )
    assert xp.main([kind, "land", identifier]) == 0
    out = capsys.readouterr().out
    if kind == "free":
        assert "no remote named origin; using the local main" in out
        assert "open the PR to main by hand" in out
    assert not gh.exists()
    assert (data / "proof").is_file()


def test_free_land_walls_the_version_before_the_pr(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, _, _ = free_patch(tmp_path, monkeypatch, files={"fix.txt": "x\n"})
    git(root, "tag", "v1.1.0")
    with pytest.raises(SystemExit) as exit_:
        land.cmd_free_land(ns("fix"))
    assert exit_.value.code == 2 and "tag v1.1.0 already exists" in capsys.readouterr().err
    assert not gh.exists() and not git(root, "ls-remote", "origin", "free-fix-x")


def test_free_land_with_evidence_integrates_publishes_and_records_tree(
    tmp_path, monkeypatch, capsys
):
    gh = fake_gh(tmp_path, monkeypatch)
    trace = tmp_path / "acceptance-ran"
    command = f"touch {trace}; exit 1"
    root, data, wt = free_patch(tmp_path, monkeypatch, acceptance=command)
    setup_command(root, tmp_path / "setup-ran", 23)
    commit(root, {"trunk.txt": "t\n"}, "trunk moved")
    git(root, "push", "-q", "origin", "main")
    branch_tree = git(wt, "rev-parse", "HEAD^{tree}")
    assert xp.main(["free", "land", "fix", "--tested-by", "legs green on abc"]) == 0
    assert not (tmp_path / "setup-ran").exists()
    assert not trace.exists() and not (data / "logs" / "free-fix-acceptance.log").exists()
    assert "Not hook-verified at land: legs green on abc" in gh.read_text().splitlines()
    assert "pr create --base main --head free-fix-x --title f --body" in gh.read_text()
    assert f"warning: skipped Acceptance `{command}`: legs green on abc" in capsys.readouterr().out
    assert git(wt, "status", "--porcelain") == "" and (wt / "trunk.txt").exists()
    assert git(wt, "ls-remote", "origin", "free-fix-x").split()[0] == git(wt, "rev-parse", "HEAD")
    git(root, "merge", "-q", "--no-ff", "free-fix-x", "-m", "PR")
    git(root, "push", "-q", "origin", "main")
    tree = (data / "stories" / "free-fix" / "tested_tree").read_text().strip()
    assert tree == git(root, "rev-parse", "HEAD^{tree}") and tree != branch_tree


def test_free_land_conflict_still_refuses(tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, data, wt = free_patch(tmp_path, monkeypatch)
    before = commit(wt, {"collision": "patch\n"}, "patch")
    git(wt, "push", "-q", "origin", "free-fix-x")
    saved = git(wt, "ls-remote", "origin", "free-fix-x")
    tree = git(wt, "rev-parse", "HEAD^{tree}")
    target = commit(root, {"collision": "trunk\n"}, "trunk")
    git(root, "push", "-q", "origin", "main")
    with pytest.raises(SystemExit) as exc:
        xp.main(["free", "land", "fix"])
    assert exc.value.code == 2
    err = capsys.readouterr().err
    assert "origin/main does not merge cleanly into free-fix-x" in err
    assert git(wt, "status", "--porcelain") == "" and git(wt, "rev-parse", "HEAD") == before
    assert git(wt, "rev-parse", "HEAD^{tree}") == tree
    assert git(wt, "ls-remote", "origin", "free-fix-x") == saved
    assert git(wt, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False) != 0
    assert "conflicted files:\ncollision" in err
    assert git(root, "rev-parse", "HEAD") == target
    assert not gh.exists() and not (data / "stories" / "free-fix" / "tested_tree").exists()


@pytest.mark.parametrize("override", [False, True])
def test_sprint_land_conflict_still_refuses(repo, tmp_path, monkeypatch, capsys, override):
    root, data, hooklog = repo
    gh = fake_gh(tmp_path, monkeypatch)
    before = commit(root, {"trunk.txt": "conflict\n"}, "conflict")
    target = git(root, "rev-parse", "main")
    git(root, "push", "-q", "origin", "sprint-1")
    origin = git(root, "ls-remote", "origin", "sprint-1")
    tree = git(root, "rev-parse", "HEAD^{tree}")
    with pytest.raises(SystemExit) as exc:
        xp.main(["sprint", "land", "1", *(["--tested-by", "r"] if override else [])])
    error = capsys.readouterr().err
    assert exc.value.code == 2 and "origin/main does not merge cleanly into sprint-1:" in error
    assert "trunk.txt" in error
    assert git(root, "status", "--porcelain") == "" and git(root, "rev-parse", "HEAD") == before
    assert git(root, "rev-parse", "main") == target
    assert git(root, "rev-parse", "HEAD^{tree}") == tree and not hooklog.exists()
    assert git(root, "ls-remote", "origin", "sprint-1") == origin
    assert git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False) != 0
    assert not gh.exists() and not (data / "sprints" / "1" / "land.json").exists()
