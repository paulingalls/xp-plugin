import argparse
import json
import os
import subprocess

import pytest
import xp
from xpcore import cards, gitx, hooks, land

CONFIG = (
    "trunk: main\nversioning: on\nversion_files: package.json\nroles:\n  reviewer: claude/opus\n"
)
CHECK = "import pathlib, sys\nsys.exit(pathlib.Path('merged.txt').read_text() != 'ok\\n')\n"
CARD = "## Sprint 1 — s\n\n#### story-001 — add   [in-progress]\nAcceptance: python3 check.py\n"


def proof_check(trace, setup=None, branch="story-001-thing", target="sprint-001"):
    return (
        "import subprocess as s\nfrom pathlib import Path\n"
        "def git(*args): return s.check_output(['git', *args], text=True).strip('\\n')\n"
        f"Path({str(trace)!r}).write_text(git('status', '--porcelain') + '\\n' + "
        "git('branch', '--show-current') + '\\n' + git('rev-parse', 'HEAD', 'HEAD^{tree}') + "
        "'\\n' + git('show', '-s', '--format=%P', 'HEAD') + '\\n')\n"
        + (f"assert Path({str(setup)!r}).is_file()\n" if setup else "")
        + "assert git('status', '--porcelain') == ''\n"
        f"assert git('branch', '--show-current') == {branch!r}\n"
        f"s.check_call(['git', 'merge-base', '--is-ancestor', {target!r}, 'HEAD'])\n"
        "if 'origin' in git('remote').split():\n"
        f"    remote = git('ls-remote', 'origin', 'refs/heads/{branch}').split()[0]\n"
        "    assert remote == git('rev-parse', 'HEAD')\n"
        + "assert Path('merged.txt').read_text() == 'ok\\n'\n"
    )


def setup_command(root, trace, exit_code=0):
    command = f"python3 {str(root / 'setup.py')!r} && exit {exit_code}"
    commit(
        root,
        {
            ".xp/config.yml": CONFIG + f"worktree_setup: {command}\n",
            "setup.py": "from pathlib import Path\nimport subprocess as s\n"
            f"Path({str(trace)!r}).write_text(str(Path.cwd()) + '\\n' + "
            "s.check_output(['git', 'branch', '--show-current'], text=True).strip() + '\\n' + "
            "s.check_output(['git', 'rev-parse', 'HEAD', 'HEAD^{tree}'], text=True))\n",
        },
        "configure setup",
    )
    return command


def git(cwd, *args, env=None, check=True):
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)
    assert proc.returncode == 0 or not check, proc.stderr
    return proc.stdout.strip() if check else proc.returncode


def commit(cwd, files, message, when=None):
    for name, text in files.items():
        (cwd / name).parent.mkdir(parents=True, exist_ok=True)
        (cwd / name).write_text(text)
    git(cwd, "add", "-A")
    env = os.environ | ({"GIT_COMMITTER_DATE": f"@{when} +0000"} if when else {})
    git(cwd, "commit", "-qm", message, env=env)
    return git(cwd, "rev-parse", "HEAD")


def manifest(version):
    return {"package.json": json.dumps({"version": version}), "CHANGELOG.md": f"## {version}\n"}


def ns(identifier, dry_run=False, tested_by=None):
    return argparse.Namespace(id=identifier, dry_run=dry_run, tested_by=tested_by)


def make_project(tmp_path, monkeypatch, config=CONFIG):
    origin, root, data = tmp_path / "origin.git", tmp_path / "repo", tmp_path / "data"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    git(tmp_path, "clone", "-q", str(origin), str(root))
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    commit(root, {".xp/config.yml": config, **manifest("1.1.0")}, "init")
    git(root, "push", "-q", "-u", "origin", "main")
    data.mkdir()
    monkeypatch.setenv("XP_DATA", str(data))
    monkeypatch.chdir(root)
    return root, data


def fake_gh(tmp_path, monkeypatch):
    (bin_ := tmp_path / "bin").mkdir()
    log = tmp_path / "gh.log"
    view = tmp_path / "gh-view.json"
    (bin_ / "gh").write_text(
        f'#!/bin/sh\necho "$@" >> {log}\n'
        f'[ "$1 $2" = "pr view" ] && {{ [ -f {view} ] && cat {view}; exit $?; }}\nexit 0\n'
    )
    (bin_ / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_}{os.pathsep}{os.environ['PATH']}")
    return log


@pytest.fixture
def story(tmp_path, monkeypatch):
    root, data = make_project(tmp_path, monkeypatch)
    (data / "plan.md").write_text(CARD)
    git(root, "switch", "-qc", "sprint-001")
    (data / "sprint_branch").write_text("sprint-001\n")
    wt = data / "worktrees" / "story-001"
    git(root, "worktree", "add", "-q", "-b", "story-001-thing", str(wt))
    seen = commit(wt, {"check.py": CHECK}, "add check")
    review = data / "stories" / "story-001" / "review-1.md"
    review.parent.mkdir(parents=True)
    review.write_text(f"no findings\nreviewed: {seen}\n")
    late = commit(wt, {"later.txt": "x\n"}, "after the review")
    # The lead annotates the review after its commit; the file's age must not cover that.
    os.utime(review, (4_000_000_000, 4_000_000_000))
    return root, data, wt, late


@pytest.mark.parametrize("override", [False, True])
def test_green_acceptance_on_the_merged_clean_tree_lands_and_closes(story, capsys, override):
    root, data, wt, late = story
    scratch = data / "scratch/story-001/nested/output"
    scratch.parent.mkdir(parents=True)
    scratch.write_bytes(b"before\x00after")
    trace = data / "proof"
    setup = data / "setup"
    setup_command(root, setup, 23 if override else 0)
    if not override:
        late = commit(wt, {"check.py": proof_check(trace, setup)}, "check clean merged tree")
    target = commit(root, {"merged.txt": "bad\n" if override else "ok\n"}, "sprint work")
    assert xp.main(["story", "land", "story-001", *(["--tested-by", "r"] if override else [])]) == 0
    output = capsys.readouterr().out
    if override:
        assert "warning: skipped Acceptance `python3 check.py`: r" in output
    assert (data / "logs" / "story-001-acceptance.log").exists() != override
    body = git(root, "log", "-1", "--format=%B")
    assert ("Not hook-verified at land: r" in body.splitlines()) == override
    if not override:
        status, branch, probe, tree, parents = trace.read_text().splitlines()
        assert status == "" and branch == "story-001-thing"
        assert parents == f"{late} {target}" and probe != late
        assert tree == git(root, "rev-parse", "HEAD^{tree}")
        assert setup.read_text().splitlines() == [str(wt), "story-001-thing", probe, tree]
    assert setup.exists() != override
    review = (data / "stories" / "story-001" / "review-1.md").read_text()
    seen = review.split("reviewed: ")[1].strip()
    assert "review-1.md" in body and f"unreviewed: {seen[:10]}..{late[:10]}" in body
    published = git(root, "ls-remote", "origin", "story-001-thing").split()[0]
    assert git(root, "rev-parse", "HEAD^2") == published != late
    assert git(root, "show", "-s", "--format=%P", published) == f"{late} {target}"
    git(root, "fetch", "origin", "refs/heads/story-001-thing")
    assert git(root, "rev-parse", "FETCH_HEAD^{tree}") == git(root, "rev-parse", "HEAD^{tree}")
    assert cards.find_card("story-001").status == "done"
    closed = json.loads((data / "landed.jsonl").read_text())
    assert closed["id"] == "story-001" and closed["merge"] == git(root, "rev-parse", "HEAD")
    assert scratch.read_bytes() == b"before\x00after"
    assert not wt.exists() and git(root, "branch", "--list", "story-001-thing") == ""


@pytest.mark.parametrize("integrated", [False, True])
def test_land_reruns_setup_after_a_hand_merge_of_the_target(story, integrated):
    root, data, wt, _ = story
    setup, trace = data / "setup", data / "proof"
    setup_command(root, setup)
    if integrated:
        target = commit(root, {"merged.txt": "ok\n"}, "sprint work")
        git(wt, "merge", "-q", target, "-m", "update branch")
    else:
        git(wt, "reset", "-q", "--hard", "sprint-001")
        commit(wt, {"merged.txt": "ok\n"}, "own content")
    # Store the expected head outside the tree so proof cannot change that head.
    expected = data / "expected"
    tip = commit(
        wt,
        {
            "check.py": proof_check(trace, setup)
            + f"assert git('rev-parse', 'HEAD') == Path({str(expected)!r}).read_text()\n"
        },
        "trace proof",
    )
    expected.write_text(tip)
    merges = git(wt, "rev-list", "--count", "--merges", "HEAD")
    assert xp.main(["story", "land", "story-001"]) == 0
    assert git(root, "rev-parse", "HEAD^2") == tip
    assert git(root, "rev-list", "--count", "--merges", "HEAD^2") == merges
    assert trace.is_file() and setup.is_file()


@pytest.mark.parametrize(
    "failing, repair", [("acceptance", False), ("acceptance", True), ("setup", False)]
)
def test_red_acceptance_refuses_and_leaves_everything_unmerged(story, capsys, failing, repair):
    root, data, wt, _ = story
    trace, setup, red = data / "red-proof", data / "setup", data / "red"
    red.touch()
    command = setup_command(root, setup, 23 if failing == "setup" else 0)
    tip = commit(
        wt,
        {"check.py": proof_check(trace) + f"assert not Path({str(red)!r}).exists()\n"},
        "trace red proof",
    )
    review = data / "stories" / "story-001" / "review-1.md"
    review.write_text(f"reviewed: {tip}\n")
    tree = git(wt, "rev-parse", "HEAD^{tree}")
    before = commit(root, {"merged.txt": "ok\n"}, "sprint work")
    with pytest.raises(SystemExit) as exit_:
        xp.main(["story", "land", "story-001"])
    err = capsys.readouterr().err
    assert exit_.value.code == 2
    cwd, branch, merged, tested = setup.read_text().splitlines()
    assert cwd == str(wt) and branch == "story-001-thing" and merged != tip and tested != tree
    if failing == "setup":
        log = data / "logs" / "story-001-land-setup.log"
        assert f"worktree_setup `{command}` exited 23; read {log}" in err
        assert log.is_file() and not trace.exists()
        assert not git(wt, "ls-remote", "origin", branch)
    else:
        assert "Acceptance exited 1" in err
        assert trace.read_text().splitlines() == ["", branch, merged, tested, f"{tip} {before}"]
        assert git(wt, "ls-remote", "origin", branch).split()[0] == merged
    assert git(wt, "rev-parse", "HEAD", "HEAD^{tree}").splitlines() == [merged, tested]
    assert git(wt, "status", "--porcelain") == "" and (wt / "merged.txt").is_file()
    assert git(wt, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False) != 0
    assert git(root, "rev-parse", "HEAD") == before
    assert cards.find_card("story-001").status == "in-progress"
    assert (data / "logs" / "story-001-acceptance.log").is_file() == (failing == "acceptance")
    assert not (data / "landed.jsonl").exists()
    red.unlink()
    if failing == "setup":
        setup_command(root, setup)
    commit(root, {"next-target.txt": "next\n"}, "target moved again")
    if repair:
        commit(wt, {"repair.txt": "fixed\n"}, "actual repair")
    assert xp.main(["story", "land", "story-001"]) == 0
    body = git(root, "log", "-1", "--format=%B")
    assert ("unreviewed:" in body) == repair
    assert cards.find_card("story-001").status == "done" and not wt.exists()


@pytest.mark.parametrize("integration", [False, True])
def test_refused_merge_reports_hook_reason_and_restores_target(story, capsys, integration):
    root, _, wt, _ = story
    before = commit(root, {"merged.txt": "ok\n"}, "sprint work")
    hook = root / ".git" / "hooks" / "pre-merge-commit"
    hook.write_text(
        "#!/bin/sh\n"
        + ("" if integration else f'[ "$PWD" != {str(root)!r} ] && exit 0\n')
        + "echo 'HOOK REASON'\nexit 1\n"
    )
    hook.chmod(0o755)
    with pytest.raises(SystemExit) as exc:
        xp.main(["story", "land", "story-001"])
    assert exc.value.code == (2 if integration else 1)
    assert git(wt, "status", "--porcelain") == ""
    assert git(root, "rev-parse", "HEAD") == before
    assert git(root, "status", "--porcelain") == ""
    assert git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False) != 0
    assert wt.exists() and cards.find_card("story-001").status == "in-progress"
    assert "HOOK REASON" in capsys.readouterr().err


def test_overlap_warns_and_never_refuses(story, capsys):
    root = story[0]
    commit(root, {"merged.txt": "ok\n", "later.txt": "x\n"}, "sprint work")
    assert land.cmd_story_land(ns("story-001")) == 0
    assert "warning: sprint-001 also changed later.txt" in capsys.readouterr().out


def free_patch(tmp_path, monkeypatch, acceptance="python3 -c 1", files=None):
    root, data = make_project(tmp_path, monkeypatch)
    card = f"#### free-fix — f   [in-progress]\nAcceptance: {acceptance}\n"
    (data / "plan.md").write_text(card)
    wt = data / "worktrees" / "free-fix"
    git(root, "worktree", "add", "-q", "-b", "free-fix-x", str(wt))
    commit(wt, manifest("1.1.1") if files is None else files, "fix")
    return root, data, wt


def test_target_moving_during_land_refuses_before_the_merge(story, monkeypatch, capsys):
    root = story[0]
    commit(root, {"merged.txt": "ok\n"}, "sprint work")

    def advance(*_):
        commit(root, {"other.txt": "x\n"}, "landed meanwhile")
        return 0

    monkeypatch.setattr(hooks, "run_acceptance", advance)
    with pytest.raises(SystemExit) as exit_:
        land.cmd_story_land(ns("story-001"))
    err = capsys.readouterr().err
    assert exit_.value.code == 2
    assert "sprint-001 moved during land; run xp.py story land story-001 again" in err
    assert git(root, "log", "-1", "--format=%s") == "landed meanwhile"
    assert cards.find_card("story-001").status == "in-progress"


def test_branch_without_commits_refuses(story, capsys):
    wt = story[2]
    git(wt, "reset", "-q", "--hard", "main")
    with pytest.raises(SystemExit) as exit_:
        land.cmd_story_land(ns("story-001"))
    assert exit_.value.code == 2 and (
        "story-001 has no commits on story-001-thing; run xp.py story story-001"
        in capsys.readouterr().err
    )
    assert cards.find_card("story-001").status == "in-progress"


@pytest.mark.parametrize(
    "spoil, named",
    [
        (lambda root, wt: git(root, "switch", "-q", "main"), "must be on sprint-001"),
        (lambda root, wt: (wt / "stray.txt").write_text("x"), "has uncommitted changes"),
    ],
)
def test_wrong_lead_branch_or_dirty_worktree_refuses(story, capsys, spoil, named):
    root, _, wt, _ = story
    commit(root, {"merged.txt": "ok\n"}, "sprint work")
    spoil(root, wt)
    before = git(root, "rev-parse", "sprint-001")
    with pytest.raises(SystemExit) as exit_:
        land.cmd_story_land(ns("story-001"))
    assert exit_.value.code == 2 and named in capsys.readouterr().err
    assert git(root, "rev-parse", "sprint-001") == before
    assert cards.find_card("story-001").status == "in-progress"


def test_missing_acceptance_binary_is_red(story, capsys):
    data = story[1]
    (data / "plan.md").write_text(CARD.replace("python3 check.py", "no-such-binary-xp"))
    with pytest.raises(SystemExit):
        land.cmd_story_land(ns("story-001"))
    assert "Acceptance exited 127" in capsys.readouterr().err
    assert cards.find_card("story-001").status == "in-progress"


def test_a_card_changed_since_spawn_is_shown_and_named_never_refused(story, capsys):
    root, data = story[0], story[1]
    (data / "stories" / "story-001" / "card-at-start.md").write_text(CARD.split("\n", 2)[2])
    (data / "plan.md").write_text(CARD.replace("check.py\n", "check.py\nAC: less.\n"))
    commit(root, {"merged.txt": "ok\n"}, "sprint work")
    assert land.cmd_story_land(ns("story-001")) == 0
    assert "- card changed since spawn" in git(root, "log", "-1", "--format=%B")
    assert "+AC: less." in capsys.readouterr().out


def test_a_land_whose_close_failed_finishes_on_rerun(story, monkeypatch, capsys):
    root, data, wt, _ = story
    commit(root, {"merged.txt": "ok\n"}, "sprint work")
    remove = gitx.worktree_remove

    def locked(*_, **__):
        raise gitx.GitError("git worktree remove: locked")

    monkeypatch.setattr(gitx, "worktree_remove", locked)
    with pytest.raises(gitx.GitError):
        land.cmd_story_land(ns("story-001"))
    merged = git(root, "rev-parse", "HEAD")
    monkeypatch.setattr(gitx, "worktree_remove", remove)
    assert land.cmd_story_land(ns("story-001")) == 0
    assert "finished a previous land of story-001" in capsys.readouterr().out
    assert cards.find_card("story-001").status == "done" and not wt.exists()
    assert json.loads((data / "landed.jsonl").read_text())["merge"] == merged


def test_a_close_that_failed_after_the_worktree_finishes_on_rerun(story, monkeypatch, capsys):
    root, data, wt, _ = story
    commit(root, {"merged.txt": "ok\n"}, "sprint work")
    with monkeypatch.context() as m:
        m.setattr(cards, "set_status", lambda *_: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            land.cmd_story_land(ns("story-001"))
    assert not wt.exists() and cards.find_card("story-001").status == "in-progress"
    assert land.cmd_story_land(ns("story-001")) == 0
    assert "finished a previous land of story-001" in capsys.readouterr().out
    assert cards.find_card("story-001").status == "done"
    assert len((data / "landed.jsonl").read_text().splitlines()) == 1


def test_an_empty_branch_beside_a_landed_sibling_still_refuses(tmp_path, monkeypatch, capsys):
    """merged_by matches the branch tip as a merge parent, not any commit it is an ancestor of."""
    root, data = make_project(tmp_path, monkeypatch)
    (data / "plan.md").write_text(CARD)
    git(root, "switch", "-qc", "sprint-001")
    (data / "sprint_branch").write_text("sprint-001\n")
    wt = data / "worktrees" / "story-001"
    git(root, "worktree", "add", "-q", "-b", "story-001-thing", str(wt))
    git(root, "branch", "-q", "sibling")
    git(root, "switch", "-q", "sibling")
    commit(root, {"s.txt": "s\n"}, "sibling work")
    git(root, "switch", "-q", "sprint-001")
    git(root, "merge", "-q", "--no-ff", "sibling", "-m", "sibling landed")
    with pytest.raises(SystemExit) as exit_:
        land.cmd_story_land(ns("story-001"))
    assert exit_.value.code == 2 and "has no commits on story-001-thing" in capsys.readouterr().err
    assert cards.find_card("story-001").status == "in-progress" and wt.exists()


def test_land_dry_run_names_merge_push_proof_without_mutation(story, tmp_path, monkeypatch, capsys):
    gh = fake_gh(tmp_path, monkeypatch)
    root, data, wt, _ = story
    target = "sprint-001"
    setup = data / "setup"
    setup_command(root, setup)
    commit(root, {"merged.txt": "ok\n"}, "target moved")
    push = data / "push"
    hook = root / ".git" / "hooks" / "pre-push"
    hook.write_text(f"#!/bin/sh\ntouch {push}\n")
    hook.chmod(0o755)
    before = git(wt, "rev-parse", "HEAD", target), git(wt, "ls-remote", "origin")
    assert xp.main(["story", "land", "story-001", "--dry-run"]) == 0
    line = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("would "))
    assert line.index("merge") < line.index("push") < line.index("run `")
    assert (git(wt, "rev-parse", "HEAD", target), git(wt, "ls-remote", "origin")) == before
    assert not setup.exists() and not push.exists() and not gh.exists()
