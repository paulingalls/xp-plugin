import json
import os

import pytest
import xp
from test_land import git, make_project
from test_sprint import repo  # noqa: F401
from xpcore import shared


def released(tmp_path, monkeypatch):
    root, data = make_project(tmp_path, monkeypatch)
    (data / "plan.md").write_text("## Sprint 1 — retro\n")
    folder = data / "sprints/1"
    folder.mkdir(parents=True)
    (folder / "release.json").write_text("{}")
    return root, data, folder


def result(monkeypatch, text="A lesson"):
    why = {"sightings": "Earlier miss", "cost": "An hour", "form": "Deletion suffices"}
    monkeypatch.setenv(
        "RETRO_RESULT",
        json.dumps(
            {
                "sightings": [{"lesson": "new:1", "text": text}],
                "proposals": [{"lessons": ["new:1"], "text": "Delete the step", "why": why}],
            }
        ),
    )


def test_new_key_reuses_dropped_lesson_without_reopening(tmp_path, monkeypatch, fake_retro):
    root, data, _ = released(tmp_path, monkeypatch)
    git(root, "remote", "remove", "origin")
    ledger = data / "lessons.md"
    seed = "- L3 [dropped] A lesson (seen: prior:0) -> lead declined\n"
    ledger.write_text(seed)
    result(monkeypatch)
    for _ in range(2):
        assert xp.main(["retro", "1"]) == 0
        assert ledger.read_text() == seed.replace("prior:0)", f"prior:0, {shared.owner()}:1)")


def test_direct_persistence_rerun_and_private_narrative(tmp_path, monkeypatch, fake_retro, capsys):
    root, data, folder = released(tmp_path, monkeypatch)
    owner = shared.owner()
    git(root, "remote", "remove", "origin")
    result(monkeypatch)
    answer = json.loads(os.environ["RETRO_RESULT"])
    answer["proposals"].append({**answer["proposals"][0], "text": "Keep evidence"})
    monkeypatch.setenv("RETRO_RESULT", "Here is the retro answer.\n" + json.dumps(answer))
    assert xp.main(["retro", "1"]) == 0
    assert (folder / "retro.md").is_file()
    ledger = data / "lessons.md"
    first = ledger.read_text()
    assert f"- L1 [proposed] A lesson (seen: {owner}:1)" in first
    for value in (
        "Delete the step",
        "Earlier miss",
        "An hour",
        "Deletion suffices",
        "Keep evidence",
    ):
        assert value in first
    output = capsys.readouterr()
    assert "PRIVATE NARRATIVE" not in output.out + output.err
    for value in (
        "Delete the step",
        "Earlier miss",
        "An hour",
        "Deletion suffices",
        str(folder / "retro.md"),
    ):
        assert value in output.out
    assert "PRIVATE NARRATIVE" in (data / "logs/1-retro.log").read_text()
    assert "--model opus" in (fake_retro / "retro-argv").read_text()
    scratch = data / "scratch/1"
    scratch.mkdir(parents=True)
    (scratch / "rerun").write_bytes(b"rerun\x00")
    monkeypatch.setenv(
        "RETRO_MARKDOWN", "## Misses\nChanged\n## Sightings\nNew\n## Proposals\nDelete\n"
    )
    assert xp.main(["retro", "1"]) == 0
    assert not scratch.exists()
    assert ledger.read_text() == first
    result(monkeypatch, "Reworded lesson")
    assert xp.main(["retro", "1"]) == 0
    revised = ledger.read_text()
    assert "A lesson" not in revised and "Keep evidence" not in revised
    assert revised.count("- L") == revised.count(f"{owner}:1") == 1
    # A replaced ID is never reissued: recover may already have shown it to the lead.
    assert "- L2 [proposed] Reworded lesson" in revised
    monkeypatch.setenv("RETRO_RESULT", '{"sightings":[{"lesson":"L2"}],"proposals":[]}')
    assert xp.main(["retro", "1"]) == 0
    assert f"[sighting] Reworded lesson (seen: {owner}:1) -> not proposed" in ledger.read_text()
    monkeypatch.setenv("RETRO_RESULT", '{"sightings":[],"proposals":[]}')
    assert xp.main(["retro", "1"]) == 0
    assert not ledger.read_text()
    assert "Changed" in (folder / "retro.md").read_text()


@pytest.mark.parametrize(
    "failure", ["exit", "missing", "malformed", "trailing", "unknown", "issue", "marker", "ledger"]
)
def test_failure_preserves_previous(tmp_path, monkeypatch, fake_retro, capsys, failure):
    from pathlib import Path

    root, data, folder = released(tmp_path, monkeypatch)
    git(root, "remote", "remove", "origin")
    old = folder / "retro.md"
    previous = "## Misses\n## Sightings\n## Proposals\n"
    old.write_text(previous)
    ledger = data / "lessons.md"
    ledger.write_text("# previous ledger\n")
    result(monkeypatch)
    if failure == "exit":
        scratch = data / "scratch/1"
        scratch.mkdir(parents=True)
        (scratch / "rerun").write_bytes(b"rerun\x00")
        monkeypatch.setenv("RETRO_EXIT", "1")
    elif failure == "missing":
        monkeypatch.setenv("RETRO_MISSING", "1")
    elif failure == "malformed":
        monkeypatch.setenv("RETRO_RESULT", "{}")
    elif failure == "trailing":
        monkeypatch.setenv(
            "RETRO_RESULT", "Here is the retro answer.\n" + os.environ["RETRO_RESULT"] + "\nDone."
        )
    elif failure == "unknown":
        monkeypatch.setenv("RETRO_RESULT", '{"sightings":[{"lesson":"L99"}],"proposals":[]}')
    elif failure == "issue":
        monkeypatch.setenv("RETRO_RESULT", '{"sightings":[{"lesson":"#780"}],"proposals":[]}')
    elif failure == "marker":
        monkeypatch.setenv(
            "RETRO_RESULT", os.environ["RETRO_RESULT"].replace("Deletion suffices", "See; #192")
        )
    else:
        original = Path.replace

        def replace(p, target):
            if target == ledger:
                raise OSError("ledger blocked")
            return original(p, target)

        monkeypatch.setattr(Path, "replace", replace)
    assert xp.main(["retro", "1"]) != 0
    if failure == "exit":
        assert not scratch.exists()
    assert old.read_text() == previous
    assert ledger.read_text() == "# previous ledger\n"
    assert "xp.py retro 1" in capsys.readouterr().err


@pytest.mark.parametrize("failure", ["harness", "role", "publish"])
def test_configuration_and_publish_failures(tmp_path, monkeypatch, fake_retro, failure):
    from pathlib import Path

    root, data, folder = released(tmp_path, monkeypatch)
    git(root, "remote", "remove", "origin")
    previous = folder / "retro.md"
    previous.write_text("old")
    ledger = data / "lessons.md"
    ledger.write_text("# old\n")
    result(monkeypatch)
    if failure == "harness":
        (tmp_path / "retro-bin/claude").unlink()
        # Isolate lookup from installed harnesses.
        from xpcore import launch

        monkeypatch.setattr(launch, "missing_harness", lambda _: "missing harness")
    elif failure == "role":
        (root / ".xp/config.yml").write_text("trunk: main\n")
    else:
        original = Path.replace

        def replace(path, target):
            if target == previous:
                raise OSError("publish denied")
            return original(path, target)

        monkeypatch.setattr(Path, "replace", replace)
    assert xp.main(["retro", "1"]) == 1
    assert previous.read_text() == "old" and ledger.read_text() == "# old\n"


def test_concurrent_clones_share_ledger(tmp_path, monkeypatch, fake_retro):
    import fcntl
    import os
    import subprocess
    import sys
    import time

    from test_xp import XP
    from xpcore import retro

    _, data, _ = released(tmp_path, monkeypatch)
    owner = shared.owner()
    second_owner = "second@" + owner.split("@")[1]
    result(monkeypatch, "Common")
    assert xp.main(["retro", "1"]) == 0
    ledger = retro.ledger_path()
    script = tmp_path / "retro-bin/claude"
    marker = tmp_path / "seat-ran"
    script.write_text(
        script.read_text().replace(
            "path = re.search", f"Path({str(marker)!r}).touch()\npath = re.search"
        )
    )
    other = tmp_path / "second"
    git(tmp_path, "clone", "-q", str(tmp_path / "origin.git"), str(other))
    other_data = tmp_path / "second-data"
    other_folder = other_data / "sprints/1"
    other_folder.mkdir(parents=True)
    (other_data / "plan.md").write_text((data / "plan.md").read_text())
    (other_folder / "release.json").write_text("{}")
    answer = {"sightings": [{"lesson": "new:1", "text": "Common"}], "proposals": []}
    env = os.environ | {"XP_DATA": str(other_data), "RETRO_RESULT": json.dumps(answer)}
    # The test holds the ledger lock while another clone's merge is due, and writes a
    # concurrent line under it: an unlocked merge finishes early or loses that line.
    with ledger.with_name(ledger.name + ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        process = subprocess.Popen(
            [sys.executable, str(XP), "retro", "1"],
            cwd=other,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        until = time.monotonic() + 20
        while not marker.exists():
            assert time.monotonic() < until and process.poll() is None, process.stdout.read()
            time.sleep(0.02)
        with ledger.open("a") as out:
            out.write("- L9 [sighting] Concurrent (seen: other:1) -> not proposed\n")
        time.sleep(1)
        assert process.poll() is None, "retro merged the ledger without its lock"
    output, _ = process.communicate(timeout=20)
    assert process.returncode == 0, output
    text = ledger.read_text()
    records = retro.parse_ledger(text)
    assert "L9" in records and len(records) == 2
    assert f"Common (seen: {owner}:1, {second_owner}:1)" in text
    assert (other_folder / "retro.md").is_file()
    result(monkeypatch, "Reworded common lesson")
    assert xp.main(["retro", "1"]) == 0
    revised = retro.parse_ledger(ledger.read_text())
    assert len(revised) == 3 and revised["L9"] == records["L9"]
    assert revised["L1"][3] == [f"{second_owner}:1"]
    assert sum(f"{owner}:1" in record[3] for record in revised.values()) == 1


@pytest.mark.parametrize("failed", [False, True])
def test_post_merge_runs_after_cleanup_and_dry_run_is_inert(
    repo,  # noqa: F811
    tmp_path,
    monkeypatch,
    capsys,
    fake_retro,
    failed,
):
    from test_land import fake_gh
    from test_sprint import merge_on_trunk
    from xpcore import config

    root, data, _ = repo
    fake_gh(tmp_path, monkeypatch)
    result(monkeypatch)
    selected = ("1", "story-001", "story-retired", "story-planned")
    outside = ("story-other", "other-sprint")
    if not failed:
        with (data / "plan.md").open("a") as out:
            out.write("\n#### story-retired — retired   [retired]\n")
            out.write("\n#### story-planned — planned   [planned]\n")
            out.write("\n## Sprint other-sprint — later\n\n#### story-other — other   [planned]\n")
        for identifier in (*selected, *outside):
            path = data / "scratch" / identifier / "nested/output"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"keep\x00output")
        for name in ("stories/story-001/evidence/old", "sprints/1/evidence/old"):
            path = data / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"permanent\x00")
    script = tmp_path / "retro-bin/claude"
    script.write_text(
        script.read_text().replace(
            "prompt = sys.stdin.read()",
            'assert Path(os.environ["XP_DATA"], "sprints/1/release.json").is_file()\n'
            'assert not Path(os.environ["XP_DATA"], "sprint_branch").exists()\n'
            'scratch = Path(os.environ["XP_DATA"], "scratch/1")\n'
            'if not os.environ.get("RETRO_EXIT"):\n'
            "    assert scratch.is_dir()\n"
            '    assert (scratch / "nested/output").read_bytes() == b"keep\\x00output"\n'
            '    (scratch / "seat-output").write_bytes(b"created during seat")\n'
            "import subprocess\n"
            'assert not subprocess.check_output(["git", "branch", "--list", "sprint-1"]).strip()\n'
            "prompt = sys.stdin.read()",
        )
    )
    assert xp.main(["sprint", "land", "1"]) == 0
    merge_on_trunk(root)
    capsys.readouterr()
    permanent = {
        path: path.read_bytes()
        for name in ("stories", "sprints")
        for path in (data / name).rglob("*")
        if path.is_file()
    }
    assert xp.main(["sprint", "post-merge", "1", "--dry-run"]) == 0
    if not failed:
        for identifier in (*selected, *outside):
            assert (
                data / "scratch" / identifier / "nested/output"
            ).read_bytes() == b"keep\x00output"
    folder = data / "sprints/1"
    assert not (folder / "release.json").exists()
    assert not (fake_retro / "retro-prompt").exists()
    assert not list(fake_retro.glob(".xp/projects/**/lessons.md*"))
    assert config.sprint_branch() == "sprint-1"
    if failed:
        monkeypatch.setenv("RETRO_EXIT", "1")
    assert xp.main(["sprint", "post-merge", "1"]) == 0
    output = capsys.readouterr()
    assert {path: path.read_bytes() for path in permanent} == permanent
    if not failed:
        for identifier in selected:
            assert not (data / "scratch" / identifier).exists()
        for identifier in outside:
            assert (
                data / "scratch" / identifier / "nested/output"
            ).read_bytes() == b"keep\x00output"
    assert "PRIVATE NARRATIVE" not in output.out + output.err
    assert (folder / "release.json").is_file()
    assert config.sprint_branch() == ""
    assert git(root, "tag", "--list") == "v1.2.0"
    if failed:
        assert "xp.py retro 1" in output.err
        assert not (folder / "retro.md").exists()
    else:
        assert str(folder / "retro.md") in output.out
        assert "Deletion suffices" in output.out


@pytest.mark.parametrize(
    "origin",
    [
        None,
        "git@github.com:Owner/Repo.git",
        "https://github.com/Owner/Repo.git",
        "git@github.com:owner/foo-bar.git",
        "https://github.com/owner-foo/bar",
    ],
)
def test_linked_worktree_path_and_explicit_role(tmp_path, monkeypatch, fake_retro, origin):
    from xpcore import retro

    root, data, folder = released(tmp_path, monkeypatch)
    owner = shared.owner()
    if origin:
        git(root, "remote", "set-url", "origin", origin)
    else:
        git(root, "remote", "remove", "origin")
    (root / ".xp/config.yml").write_text(
        """trunk: main
roles:
  reviewer: claude/fallback
  retro: claude/explicit
"""
    )
    git(root, "add", ".xp/config.yml")
    git(root, "commit", "-qm", "explicit retro")
    linked = tmp_path / "linked"
    git(root, "worktree", "add", "-qb", "linked", str(linked))
    monkeypatch.chdir(linked)
    result(monkeypatch)
    assert xp.main(["retro", "1"]) == 0
    project = (
        "owner/foo-bar"
        if origin and "foo-bar" in origin
        else ("owner-foo/bar" if origin and "owner-foo" in origin else "owner/repo")
    )
    expected = (
        fake_retro / ".xp/projects" / project / "lessons.md" if origin else data / "lessons.md"
    )
    assert retro.ledger_path() == expected
    assert f"(seen: {owner}:1)" in expected.read_text()
    assert "--model explicit" in (fake_retro / "retro-argv").read_text()
    assert (folder / "retro.md").is_file()


def test_refresh_filed_proposals(tmp_path, monkeypatch, fake_retro, capsys):
    from xpcore import retro

    root, data, _folder = released(tmp_path, monkeypatch)
    owner = shared.owner()
    (root / ".xp/config.yml").open("a").write("\ngithub_issues: off\n")
    path = retro.ledger_path()
    path.parent.mkdir(parents=True)
    lines = [
        f"- L{i} [proposed] Lesson {i} (seen: prior:0) -> proposal: act; why; #{i}\n"
        for i in range(1, 8)
    ]
    path.write_text("".join(lines))
    gh = tmp_path / "retro-bin/gh"
    gh.write_text(
        "#!/usr/bin/env python3\nimport json, sys\nfrom pathlib import Path\n"
        f"with Path({str(data / 'queries')!r}).open('a') as f:\n"
        "    f.write(json.dumps(sys.argv[1:])+'\\n')\n"
        "if sys.argv[1:3] == ['repo', 'view']:\n"
        '    print(\'{"nameWithOwner":"owner/project"}\'); sys.exit()\n'
        "if sys.argv[1:3] == ['api', 'graphql']:\n"
        '    print(\'[{"data":{"repository":{"issues":{"nodes":[]}}}}]\'); sys.exit()\n'
        "n = int(sys.argv[3])\n"
        "if n == 4: sys.exit('lookup unavailable')\n"
        "print(json.dumps({1: {'state':'CLOSED','stateReason':'COMPLETED'}, "
        "2: {'state':'CLOSED','stateReason':'NOT_PLANNED'}, "
        "3: {'state':'OPEN','stateReason':None}, "
        "5: {}, 6: {'state':'CLOSED','stateReason':'OTHER'}, 7: []}[n]))\n"
    )
    gh.chmod(0o755)
    monkeypatch.setenv("RETRO_RESULT", '{"sightings":[{"lesson":"L3"}],"proposals":[]}')
    assert xp.main(["retro", "1"]) == 0
    text = path.read_text()
    assert not (data / "queries").exists()
    assert lines[0] in text and lines[1] in text
    assert f"Lesson 3 (seen: prior:0, {owner}:1)" in text
