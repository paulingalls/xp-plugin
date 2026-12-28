import os
import subprocess

import pytest
import xp
from test_land import commit, fake_gh, git, make_project
from xpcore import launch

pytest_plugins = ["test_sprint_fixer"]


@pytest.mark.parametrize("returncode", [0, 1])
def test_fixes_review_requires_a_successful_written_file(repo, monkeypatch, capsys, returncode):
    _, data = repo
    out = data / "sprints" / "1" / "review-1.fixes.md"

    def run_agent(role, prompt, cwd, log_id):
        if role == "fixer":
            commit(cwd, {"changed.txt": "fix\n" * 150}, "fix")
        if role == "reviewer":
            if returncode:
                out.write_text("partial findings\n")
            return subprocess.CompletedProcess([], returncode, "plausible findings\n", "")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    with pytest.raises(SystemExit) as exit_:
        xp.main(["sprint", "review", "1"])
    assert exit_.value.code == 1
    output = capsys.readouterr()
    assert str(data / "logs" / "sprint-1-reviewer-1-fixes.log") in output.err
    assert "xp.py sprint land" not in output.out
    assert "reviewed:" not in (out.read_text() if out.exists() else "")


@pytest.mark.parametrize("evidence", ["fixes", "angles", "legacy", "absent"])
def test_sprint_land_discloses_commits_after_last_recorded_round(tmp_path, monkeypatch, evidence):
    root, data = make_project(tmp_path, monkeypatch, config="trunk: main\nversioning: off\n")
    (data / "plan.md").write_text("## Sprint 1 — s\n")
    base = git(root, "rev-parse", "origin/main")
    git(root, "switch", "-qc", "sprint-1")
    hook = root / ".githooks" / "sprint"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\nexit 0\n")
    hook.chmod(0o755)
    older = commit(root, {"site.txt": "older"}, "older review")
    angle = commit(root, {"site.txt": "angle"}, "angle review")
    fixes = commit(root, {"site.txt": "fixes"}, "fixes review")
    folder = data / "sprints" / "1"
    folder.mkdir(parents=True)
    seen = base
    if evidence != "absent":
        (folder / "review-11.design.md").write_text("unstamped newer round\n")
        old = folder / "review-9.fixes.md"
        old.write_text("old findings\n")
        if evidence != "legacy":
            old.write_text(f"old findings\nreviewed: {older}\n")
            (folder / "review-10.test-vacuity.md").write_text(f"angle\nreviewed: {angle}\n")
            # The lead's walk record shares the review-<n>.<name>.md shape and quotes review output.
            (folder / "review-10.walk.md").write_text(f"pasted\nreviewed: {'0' * 40}\n")
            seen = angle
            if evidence == "fixes":
                (folder / "review-10.fixes.md").write_text(f"fixes\nreviewed: {fixes}\n")
                seen = fixes
        os.utime(old, (4_000_000_000, 4_000_000_000))
    tip = commit(root, {"lead.txt": "later"}, "later lead work")
    gh = fake_gh(tmp_path, monkeypatch)
    assert xp.main(["sprint", "land", "1"]) == 0
    lines = [line for line in gh.read_text().splitlines() if line.startswith("unreviewed:")]
    assert lines == [f"unreviewed: {seen[:10]}..{tip[:10]} ^{base[:10]}"]


@pytest.mark.parametrize(
    ("commits", "reviewed"),
    [
        ([{"src/core.py": 149}], False),
        ([{"src/core.py": 150}], True),
        ([{"src/core.py": 100}, {"src/other.py": 60}], True),
        ([{"src/core.py": 100}, {"src/core.py": 0}], True),  # deleted lines count
        ([{"src/latest/attestation.py": 150}], True),
        (
            [
                {
                    "src/video/follow_tests/body.rs": 400,
                    "src/framing_tests.rs": 400,
                    "tests/test_x.py": 400,
                    "app/x.test.ts": 400,
                    "e2e/login.spec.ts": 400,
                    "docs/guide.md": 400,
                    "src/core.py": 149,
                }
            ],
            False,
        ),
    ],
)
def test_fixes_review_runs_only_for_a_large_fix_pass(repo, monkeypatch, capsys, commits, reviewed):
    data = repo[1]
    out = data / "sprints" / "1" / "review-1.fixes.md"
    roles = []

    def run_agent(role, prompt, cwd, log_id):
        roles.append(role)
        if role == "fixer":
            for files in commits:
                commit(cwd, {path: "x\n" * lines for path, lines in files.items()}, "fix")
        if role == "reviewer":
            out.write_text("no findings\n")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    assert xp.main(["sprint", "review", "1"]) == 0
    output = capsys.readouterr().out
    assert ("reviewer" in roles) is reviewed
    assert out.exists() is reviewed
    assert ("no fixes review: 149 lines outside tests and Markdown" in output) is not reviewed
    assert "xp.py sprint land 1" in output


def test_fixes_review_counts_an_angle_reviewers_commit(repo, monkeypatch):
    out = repo[1] / "sprints" / "1" / "review-1.fixes.md"

    def run_agent(role, prompt, cwd, log_id):
        if log_id == "sprint-1-reviewer-1-security":
            commit(cwd, {"src/angle.py": "x\n" * 500}, "against the charter")
        if role == "fixer":
            commit(cwd, {"src/core.py": "x\n" * 10}, "small fix")
        if role == "reviewer":
            out.write_text("no findings\n")
        return subprocess.CompletedProcess([], 0, "finding\n", "")

    monkeypatch.setattr(launch, "run_agent", run_agent)
    assert xp.main(["sprint", "review", "1"]) == 0
    assert out.exists()


@pytest.mark.parametrize("repair", [False, True])
def test_reviewed_sprint_disclosure_survives_red_and_further_trunk_merges(
    tmp_path, monkeypatch, repair
):
    root, data = make_project(tmp_path, monkeypatch, config="trunk: main\nversioning: off\n")
    (data / "plan.md").write_text("## Sprint 1 — s\n")
    git(root, "switch", "-qc", "sprint-1")
    allow = tmp_path / "allow"
    hook = root / ".githooks/sprint"
    hook.parent.mkdir()
    hook.write_text(f"#!/bin/sh\ntest -f {allow}\n")
    hook.chmod(0o755)
    seen = commit(root, {"own": "work"}, "reviewed sprint")
    folder = data / "sprints/1"
    folder.mkdir(parents=True)
    (folder / "review-1.fixes.md").write_text(f"ok\nreviewed: {seen}\n")
    gh = fake_gh(tmp_path, monkeypatch)
    for attempt in range(3):
        git(root, "switch", "-q", "main")
        commit(root, {f"peer-{attempt}": "work"}, f"peer {attempt}")
        git(root, "push", "-q", "origin", "main")
        git(root, "switch", "-q", "sprint-1")
        if attempt == 0:
            with pytest.raises(SystemExit):
                xp.main(["sprint", "land", "1"])
            assert not gh.exists()
            allow.touch()
        else:
            tip = git(root, "rev-parse", "HEAD")
            if repair:
                tip = commit(root, {"fix": str(attempt)}, "lead repair")
            base = git(root, "merge-base", "HEAD", "main")
            assert xp.main(["sprint", "land", "1"]) == 0
            lines = [line for line in gh.read_text().splitlines() if line.startswith("unreviewed:")]
            expected = [f"unreviewed: {seen[:10]}..{tip[:10]} ^{base[:10]}"] if repair else []
            assert lines[-1:] == expected
            if repair:
                subjects = git(root, "log", "--format=%s", *lines[-1].split()[1:])
                assert "lead repair" in subjects and "peer" not in subjects
            gh.unlink()


@pytest.mark.parametrize("refusal", ["none", "server", "lease"])
def test_post_merge_deletes_only_contained_slate_branches_without_pre_push(
    tmp_path, monkeypatch, fake_retro, capsys, refusal
):
    from test_sprint import merge_on_trunk
    from xpcore import config

    root, data = make_project(tmp_path, monkeypatch)
    (data / "plan.md").write_text(
        "## Sprint 1 — s\n"
        "#### story-001 — done   [done]\n"
        "#### story-002 — retired   [retired]\n"
        "#### story-003 — planned   [planned]\n"
        "#### story-004 — stranger   [done]\n"
        "## Sprint 2 — other\n#### story-005 — other   [done]\n"
    )
    git(root, "switch", "-qc", "sprint-1")
    (data / "sprint_branch").write_text("sprint-1\n")
    hook = root / ".githooks/sprint"
    hook.parent.mkdir()
    hook.write_text("#!/bin/sh\nexit 0\n")
    hook.chmod(0o755)
    tip = commit(
        root, {"package.json": '{"version":"1.2.0"}', "CHANGELOG.md": "## 1.2.0\n"}, "work"
    )
    candidates = ["story-001-done", "story-002-retired", "story-003-planned"]
    for branch in [*candidates, "story-001-done-other", "story-005-other"]:
        git(root, "branch", branch)
        git(root, "push", "-q", "origin", branch)
    for branch in ["story-001-unmerged", "story-004-stranger"]:
        git(root, "switch", "-qc", branch, "main")
        commit(root, {branch: "keep"}, "uncontained")
        git(root, "push", "-q", "origin", branch)
    git(root, "switch", "-q", "sprint-1")
    fake_gh(tmp_path, monkeypatch)
    assert xp.main(["sprint", "land", "1"]) == 0
    merge_on_trunk(root)
    origin = tmp_path / "origin.git"
    if refusal == "lease":
        extra = git(
            root,
            "--git-dir",
            str(origin),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@e",
            "commit-tree",
            f"{tip}^{{tree}}",
            "-p",
            tip,
            "-m",
            "another clone advanced",
        )
        git(root, "--git-dir", str(origin), "update-ref", "refs/heads/story-002-retired", extra)
    before = git(root, "ls-remote", "--heads", "origin").splitlines()
    marker = tmp_path / "pre-push-ran"
    pre_push = root / ".git/hooks/pre-push"
    pre_push.write_text(f"#!/bin/sh\ntouch {marker}\nexit 1\n")
    pre_push.chmod(0o755)
    received = tmp_path / "received"
    receive = origin / "hooks/pre-receive"
    receive.write_text(f"#!/bin/sh\ncat >> {received}\nexit {int(refusal == 'server')}\n")
    receive.chmod(0o755)
    assert xp.main(["sprint", "post-merge", "1"]) == 0
    after = git(root, "ls-remote", "--heads", "origin").splitlines()
    deleted = (
        []
        if refusal == "server"
        else [c for c in candidates if refusal != "lease" or c != "story-002-retired"]
    )
    assert after == [
        line for line in before if line.split()[1].removeprefix("refs/heads/") not in deleted
    ]
    rows = [line.split() for line in received.read_text().splitlines()]
    assert {row[2] for row in rows} == {
        f"refs/heads/{c}" for c in (candidates if refusal != "lease" else deleted)
    }
    assert all(row[1] == "0" * 40 for row in rows)
    assert not marker.exists()
    assert (data / "sprints/1/release.json").is_file()
    assert git(root, "tag", "--list", "v1.2.0") == "v1.2.0"
    assert not config.sprint_branch() and not git(root, "branch", "--list", "sprint-1")
    output = capsys.readouterr().out
    if refusal in ("server", "lease"):
        assert "warning:" in output and "release already happened" in output
