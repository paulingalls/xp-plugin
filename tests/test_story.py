import os
import re
import subprocess
import sys

import pytest
import xp
from xpcore import config

FAKE = """\
import json, os, re, subprocess, sys
prompt = sys.stdin.read()
paths = dict(re.findall(r"^- ([A-Z_]+): (.+)$", prompt, re.M))
role = re.search(r"^===== Your charter: (\\S+) =====$", prompt, re.M)[1]
data = os.environ["XP_DATA"]
with open(os.path.join(data, "roles.txt"), "a") as out:
    out.write(role + "\\n")
with open(os.path.join(data, f"{role}.prompt"), "w") as out:
    out.write(prompt)
key = {"planner": "PLAN_PATH", "executor": "HANDBACK_PATH"}.get(role, "FINDINGS_PATH")
env = {"planner": "FAKE_PLAN_QUESTION", "plan-reviewer": "FAKE_QUESTION",
       "executor": "FAKE_HANDBACK_QUESTION"}.get(role, "")
extra = os.environ.get(env, "")
with open(paths[key], "w") as out:
    out.write(f"{role} wrote this\\n{extra}\\n")
if role == "plan-reviewer":  # it edits the card and plan in place, after its findings
    with open(paths["PLAN_PATH"], "a") as out:
        out.write("corrected\\n")
    if files := os.environ.get("FAKE_FILES"):
        card = os.path.join(data, "plan.md")
        text = open(card).read().replace("Files: a.py, b.py", files)
        open(card, "w").write(text)
if role == "executor" and not os.environ.get("FAKE_NO_COMMIT"):
    with open("feature.txt", "a") as out:
        out.write("x\\n")
    if note := paths.get("CHANGE_NOTE_PATH"):
        os.makedirs(os.path.dirname(note), exist_ok=True)
        with open(note, "w") as out:
            out.write("Bump: patch\\nRepair the widget.\\nRelease steps: none.\\n")
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-qm", "feat"], check=True)
if role == "reviewer" and os.environ.get("FAKE_REVIEW_COMMITS"):
    for subject in ("review fix one", "review fix two"):
        subprocess.run(["git", "commit", "--allow-empty", "-qm", subject], check=True)
if role == "executor" and os.environ.get("FAKE_EXEC_PLAN"):  # a deviations note
    with open(os.path.join(os.path.dirname(paths[key]), "plan.md"), "a") as out:
        out.write("deviation\\n")
if role == "executor" and os.environ.get("FAKE_EXIT"):
    sys.exit(1)
print(json.dumps({"type": "result", "result": "done"}))
"""
PLAN = """\
## Sprint 1 — s
#### story-001 — Add the widget   [planned]
Context: c.
Files: a.py, b.py
Acceptance: true
#### story-002 — One file   [planned]
Files: a.py
"""


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root, data, bin_dir = tmp_path / "repo", tmp_path / "data", tmp_path / "bin"
    for path in (root / ".xp", data, bin_dir):
        path.mkdir(parents=True)
    (root / ".xp" / "config.yml").write_text(
        "versioning: off\nroles:\n  planner: claude/s\n  executor: claude/s\n  reviewer: claude/o\n"
    )
    for var in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{var}_NAME", "t")
        monkeypatch.setenv(f"{var}_EMAIL", "t@e")
    git("init", "-q", "-b", "main", cwd=root)
    git("add", "-A", cwd=root)
    git("commit", "-qm", "init", cwd=root)
    git("checkout", "-qb", "sprint-001", cwd=root)
    git("commit", "-q", "--allow-empty", "-m", "sprint work", cwd=root)
    git("checkout", "-q", "main", cwd=root)
    (data / "sprint_branch").write_text("sprint-001\n")
    (data / "plan.md").write_text(PLAN)
    (bin_dir / "claude").write_text(f"#!{sys.executable}\n{FAKE}")
    (bin_dir / "claude").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("XP_DATA", str(data))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.chdir(root)
    return data


def story(data, card_id):
    return data / "stories" / card_id


def test_single_file_card_skips_planning(repo):
    assert xp.main(["story", "story-002"]) == 0
    assert sorted(p.name for p in story(repo, "story-002").iterdir()) == [
        "card-at-start.md",
        "handback.md",
        "review-1.md",
        "setup.ok",
        "worktrees.before",
    ]
    assert not (repo / "logs" / "story-002-planner.log").exists()


def test_full_walk_then_rerun_is_a_noop(repo, capsys):
    assert xp.main(["story", "story-001"]) == 0
    initial_out = capsys.readouterr().out
    assert_fix_next(initial_out, repo, "story-001")
    sdir = story(repo, "story-001")
    names = {"plan.md", "plan-review.md", "handback.md", "review-1.md", "setup.ok"}
    names.update({"card-at-start.md", "worktrees.before"})
    assert {p.name for p in sdir.iterdir()} == names
    assert "[in-progress]" in (repo / "plan.md").read_text().splitlines()[1]
    wt = repo / "worktrees" / "story-001"
    assert git("branch", "--show-current", cwd=wt).stdout.strip() == "story-001-add-the-widget"
    assert git("log", "--format=%s", "sprint-001..HEAD", cwd=wt).stdout.split() == ["feat"]
    out = initial_out
    assert f"review at {sdir / 'review-1.md'}" in out and "reviewer wrote this" in out

    assert xp.main(["story", "story-001"]) == 0
    out = capsys.readouterr().out
    assert "nothing missing" in out
    assert_fix_next(out, repo, "story-001")
    assert not (sdir / "review-2.md").exists()


@pytest.mark.parametrize(
    "filename,env", [("plan.md", "FAKE_PLAN_QUESTION"), ("plan-review.md", "FAKE_QUESTION")]
)
@pytest.mark.parametrize("narrowed", [False, True])
def test_question_stops_until_the_line_is_answered(
    repo, monkeypatch, capsys, filename, env, narrowed
):
    if narrowed:
        monkeypatch.setenv("FAKE_FILES", "Files: a.py")
    monkeypatch.setenv(env, "QUESTION: which store?")
    assert xp.main(["story", "story-001"]) == 3
    out = capsys.readouterr().out
    sdir = story(repo, "story-001")
    source = sdir / filename
    assert f"{source}: QUESTION: which store?" in out
    assert "answer it in the card or in the file named with it" in out
    assert "rewrite the line in that file as `ANSWERED QUESTION: <question> -> <ruling>`" in out
    assert "delete the QUESTION line" not in out
    assert f"delete {sdir / 'plan-review.md'}" in out
    assert roles(repo) == ["planner", "plan-reviewer"]
    assert not (sdir / "handback.md").exists()
    assert xp.main(["story", "story-001"]) == 3
    assert roles(repo) == [] and not (sdir / "handback.md").exists()

    plan = repo / "plan.md"
    plan.write_text(plan.read_text().replace("Context: c.", "Context: c. Store: sqlite."))
    answer = "ANSWERED QUESTION: which store? -> sqlite"
    source.write_text(source.read_text().replace("QUESTION: which store?", answer))
    assert xp.main(["story", "story-001"]) == 0
    assert answer in source.read_text()
    assert roles(repo) == ["executor", "reviewer"]
    assert (sdir / "handback.md").is_file() and (sdir / "review-1.md").is_file()
    log = (repo / "logs" / "story-001-plan-reviewer.log").read_text()
    assert log.count("===== story-001-plan-reviewer") == 1


def test_dirty_lead_tree_refuses(repo, capsys):
    (repo.parent / "repo" / ".xp" / "config.yml").write_text("roles:\n")
    with pytest.raises(SystemExit) as exc:
        xp.main(["story", "story-001"])
    assert exc.value.code == 2 and "git status" in capsys.readouterr().err
    assert not (repo / "worktrees").exists()


def test_story_without_sprint_branch_refuses(repo, capsys):
    (repo / "sprint_branch").unlink()
    with pytest.raises(SystemExit):
        xp.main(["story", "story-001"])
    assert "xp.py sprint open" in capsys.readouterr().err


def test_dry_run_names_stages_and_touches_nothing(repo, capsys):
    assert xp.main(["story", "story-001", "--dry-run"]) == 0
    expected = "would run worktree, planner, plan-reviewer, executor, reviewer"
    assert expected in capsys.readouterr().out
    assert not (repo / "worktrees").exists() and "[planned]" in (repo / "plan.md").read_text()


@pytest.mark.parametrize("setting", ["on", "off"])
def test_free_mints_its_card_then_stops_for_the_lead(repo, capsys, setting):
    config_path = repo.parent / "repo" / ".xp/config.yml"
    config_path.write_text(config_path.read_text() + f"github_issues: {setting}\n")
    git("add", "-A", cwd=config_path.parent.parent)
    git("commit", "-qm", "configure issues", cwd=config_path.parent.parent)
    assert xp.main(["free", "fix-typo"]) == 0
    plan = (repo / "plan.md").read_text()
    assert plan.endswith("## Free\n\n#### free-fix-typo — fix-typo   [planned]\n")
    next_line = next(
        line for line in capsys.readouterr().out.splitlines() if line.startswith("next:")
    )
    choice = (
        " here or xp.py card publish free-fix-typo if you will not run it now"
        if setting == "on"
        else ""
    )
    assert next_line == (
        "next: read .xp/system.md, then write Context, Measure, AC, Files and Acceptance under it,"
        f" then run xp.py free fix-typo{choice}"
    )
    assert roles(repo) == []
    assert not story(repo, "free-fix-typo").exists()
    assert not (repo / "worktrees" / "free-fix-typo").exists()
    (repo / "plan.md").write_text(plan + "Files: a.py\n")
    assert xp.main(["free", "free-fix-typo"]) == 0
    assert (repo / "plan.md").read_text().count("free-fix-typo") == 1
    wt = repo / "worktrees" / "free-fix-typo"
    assert git("branch", "--show-current", cwd=wt).stdout.strip() == "free-fix-typo"
    assert git("log", "--format=%s", "main..HEAD", cwd=wt).stdout.split() == ["feat"]
    assert (story(repo, "free-fix-typo") / "review-1.md").is_file()
    angle = (config.plugin_root() / "angles" / "test-vacuity.md").read_text().strip()
    prompt = (repo / "reviewer.prompt").read_text()
    assert prompt.partition("===== Angle =====\n")[2].split("\n===== ")[0].strip() == angle
    assert xp.main(["story", "review", "free-fix-typo"]) == 0
    assert (story(repo, "free-fix-typo") / "review-2.md").is_file()


def roles(data):
    path = data / "roles.txt"
    roles_run = path.read_text().split() if path.exists() else []
    path.unlink(missing_ok=True)
    return roles_run


def test_a_lead_commit_after_review_reruns_only_the_reviewer(repo, monkeypatch, capsys):
    assert xp.main(["story", "story-001"]) == 0
    assert roles(repo) == ["planner", "plan-reviewer", "executor", "reviewer"]
    assert "reviewer commits" not in capsys.readouterr().out
    sdir, wt = story(repo, "story-001"), repo / "worktrees" / "story-001"
    review = sdir / "review-1.md"
    head = git("rev-parse", "HEAD", cwd=wt).stdout.strip()
    assert review.read_text().endswith(f"reviewed: {head}\n")
    (wt / "lead.txt").write_text("lead\n")
    git("add", "-A", cwd=wt)
    git("commit", "-qm", "lead fix", cwd=wt)
    # The lead annotates the review after committing: a newer file covers nothing new.
    review.write_text(review.read_text() + "lead: fixed it\n")
    os.utime(review, (4_000_000_000, 4_000_000_000))
    monkeypatch.setenv("FAKE_REVIEW_COMMITS", "1")
    assert xp.main(["story", "story-001"]) == 0
    assert roles(repo) == ["reviewer"] and (sdir / "review-2.md").is_file()
    out = capsys.readouterr().out
    block = out.split("reviewer commits:")[1].split("next:")[0]
    for line in git("log", "-2", "--format=%h %s", cwd=wt).stdout.splitlines():
        assert line in block
    assert "feat" not in block and "lead fix" not in block
    assert f"the lead's to accept, change or revert in {wt}" in block
    head = git("rev-parse", "HEAD", cwd=wt).stdout.strip()
    assert (sdir / "review-2.md").read_text().endswith(f"reviewed: {head}\n")


def test_a_handback_without_commits_reruns_the_executor(repo, monkeypatch, capsys):
    assert xp.main(["story", "story-002"]) == 0
    monkeypatch.setenv("GIT_COMMITTER_DATE", "@2000000000 +0000")  # not the reviewed commit
    roles(repo)
    git("reset", "-q", "--hard", "sprint-001", cwd=repo / "worktrees" / "story-002")
    capsys.readouterr()
    assert xp.main(["story", "story-002", "--dry-run"]) == 0
    assert "would run executor, reviewer" in capsys.readouterr().out
    assert xp.main(["story", "story-002"]) == 0
    assert roles(repo) == ["executor", "reviewer"]


def test_the_reviewer_sees_the_card_as_spawned_and_as_it_is_now(repo, capsys):
    assert xp.main(["story", "story-002"]) == 0
    spawned = (story(repo, "story-002") / "card-at-start.md").read_text()
    assert spawned.startswith("#### story-002 — One file   [in-progress]\nFiles: a.py")
    prompt = (repo / "reviewer.prompt").read_text()
    assert "===== Angle =====" not in prompt
    assert "## Card changes since spawn\n(none)" in prompt
    # A map and the command, not the hunks: the reviewer pulls the diff per file itself.
    assert "### Files\n" in prompt and " feature.txt " in prompt and "`git diff " in prompt
    assert "\n+" not in prompt.split("### Files")[1].split("## Handback")[0]
    plan = repo / "plan.md"
    plan.write_text(plan.read_text().replace("Files: a.py\n", "Files: a.py\nAC: less.\n"))
    capsys.readouterr()
    assert xp.main(["story", "review", "story-002"]) == 0
    assert_fix_next(capsys.readouterr().out, repo, "story-002")
    prompt = (repo / "reviewer.prompt").read_text()
    assert "## Card changes since spawn\n--- card as spawned\n+++ card now\n" in prompt
    assert "\n+AC: less.\n" in prompt
    assert xp.main(["story", "story-002"]) == 0
    assert (story(repo, "story-002") / "card-at-start.md").read_text() == spawned


def test_a_deleted_plan_replans_and_rereviews_the_plan(repo):
    assert xp.main(["story", "story-001"]) == 0
    roles(repo)
    (story(repo, "story-001") / "plan.md").unlink()
    assert xp.main(["story", "story-001"]) == 0
    assert roles(repo) == ["planner", "plan-reviewer"]


def test_an_executor_edit_to_the_plan_does_not_rereview_it(repo, monkeypatch):
    monkeypatch.setenv("FAKE_EXEC_PLAN", "1")
    assert xp.main(["story", "story-001"]) == 0
    assert roles(repo) == ["planner", "plan-reviewer", "executor", "reviewer"]


def test_questions_in_both_sources_block_independently(repo, monkeypatch, capsys):
    monkeypatch.setenv("FAKE_PLAN_QUESTION", "- QUESTION (lead): which store?")
    monkeypatch.setenv("FAKE_QUESTION", "**QUESTION:** which region?")
    assert xp.main(["story", "story-001"]) == 3
    sdir = story(repo, "story-001")
    plan, review = sdir / "plan.md", sdir / "plan-review.md"
    out = capsys.readouterr().out
    assert f"{plan}: - QUESTION (lead): which store?" in out
    assert f"{review}: **QUESTION:** which region?" in out
    assert roles(repo) == ["planner", "plan-reviewer"]
    assert not (sdir / "handback.md").exists()

    region = "ANSWERED QUESTION: which region? -> west"
    review.write_text(review.read_text().replace("**QUESTION:** which region?", region))
    assert xp.main(["story", "story-001"]) == 3
    out = capsys.readouterr().out
    assert f"{plan}: - QUESTION (lead): which store?" in out and "which region?" not in out
    assert roles(repo) == [] and not (sdir / "handback.md").exists()

    store = "ANSWERED QUESTION: which store? -> sqlite"
    plan.write_text(plan.read_text().replace("- QUESTION (lead): which store?", store))
    assert xp.main(["story", "story-001"]) == 0
    assert store in plan.read_text() and region in review.read_text()
    assert roles(repo) == ["executor", "reviewer"]


def test_story_review_dry_run_launches_nothing(repo, capsys):
    assert xp.main(["story", "story-002"]) == 0
    roles(repo)
    capsys.readouterr()
    assert xp.main(["story", "review", "story-002", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "would run the reviewer over " in out and "..HEAD" not in out
    assert roles(repo) == [] and not (story(repo, "story-002") / "review-2.md").exists()


@pytest.mark.parametrize(
    ("env", "said"), [("FAKE_NO_COMMIT", "committed nothing"), ("FAKE_EXIT", "exited 1")]
)
def test_a_failed_executor_names_its_log_and_reruns(repo, monkeypatch, capsys, env, said):
    monkeypatch.setenv(env, "1")
    with pytest.raises(SystemExit) as exc:
        xp.main(["story", "story-002"])
    err = capsys.readouterr().err
    assert exc.value.code == 1 and said in err
    assert str(repo / "logs" / "story-002-executor.log") in err
    assert not (story(repo, "story-002") / "handback.md").exists()


def test_each_stage_reads_the_card_as_the_last_stage_left_it(repo, monkeypatch):
    monkeypatch.setenv("FAKE_FILES", "Files: a.py, b.py, c.py")
    assert xp.main(["story", "story-001"]) == 0
    assert "Files: a.py, b.py, c.py" in (repo / "executor.prompt").read_text()


@pytest.mark.parametrize("command,card_id", [("story", "story-001"), ("free", "free-fix-syntax")])
@pytest.mark.parametrize("dry", [False, True])
def test_start_refuses_invalid_acceptance_before_any_stage(repo, capsys, command, card_id, dry):
    plan = repo / "plan.md"
    text = PLAN.replace("Acceptance: true", "Acceptance: true '(a' (b)")
    if command == "free":
        text += (
            f"## Free\n#### {card_id} — fix-syntax   [planned]\n"
            "Files: a.py\nAcceptance: true '(a' (b)\n"
        )
    plan.write_text(text)
    with pytest.raises(SystemExit) as exit_:
        xp.main([command, card_id.removeprefix("free-"), *(["--dry-run"] if dry else [])])
    err = capsys.readouterr().err
    assert exit_.value.code == 2 and card_id in err and "syntax error" in err.lower()
    assert roles(repo) == [] and not story(repo, card_id).exists()
    assert not (repo / "worktrees").exists() and plan.read_text() == text


def assert_fix_next(out, data, card_id):
    next_line = "\n".join(line for line in out.splitlines() if line.startswith("next:"))
    land = (
        f"xp.py free land {card_id[5:]}"
        if card_id.startswith("free-")
        else f"xp.py story land {card_id}"
    )
    for phrase in (
        "judge every finding under JUDGMENT",
        "drop with a reason",
        "xp.py debt under both bars",
        "unmet ACs and lead-reserved choices are the lead's, with the human where needed",
        f"apply or reject every card change proposed in {story(data, card_id) / 'handback.md'}",
        f"editing {data / 'plan.md'} for accepted changes before land",
        "fix findings with commits in",
        str(data / "worktrees" / card_id),
        land,
        "commits after the review are listed as unreviewed",
        "a fix made after review names its finding and the mutation it observed red"
        " in the commit body",
        "optional",
        f"delete {story(data, card_id) / 'handback.md'}",
        "re-run the executor",
        "only for a finding needing a fresh implementation",
    ):
        assert phrase in next_line


@pytest.mark.parametrize("command,name", [("story", "story-001"), ("free", "blocked")])
def test_handback_question_stops_review_until_answered(repo, monkeypatch, capsys, command, name):
    card_id = name if command == "story" else f"free-{name}"
    if command == "free":
        plan = repo / "plan.md"
        plan.write_text(
            plan.read_text() + f"\n## Free\n#### {card_id} — blocked   [planned]\n"
            "Context: c.\nMeasure: m.\nAC: a.\nFiles: a.py\nAcceptance: true\n"
        )
    monkeypatch.setenv("FAKE_HANDBACK_QUESTION", "QUESTION: simulator unavailable")
    assert xp.main([command, name]) == 3
    sdir, wt = story(repo, card_id), repo / "worktrees" / card_id
    handback = sdir / "handback.md"
    out = capsys.readouterr().out
    assert f"{handback}: QUESTION: simulator unavailable" in out
    for phrase in (
        "clear the block",
        f"delete {handback}",
        "re-run the executor",
        "when the work is unfinished",
        f"rewrite the line in {handback} as `ANSWERED QUESTION: <question> -> <ruling>`",
        "committed part should be judged as it stands",
        f"xp.py {command} {name}",
    ):
        assert phrase in out
    assert "delete the QUESTION line" not in out
    assert roles(repo) == (
        ["planner", "plan-reviewer", "executor"] if command == "story" else ["executor"]
    )
    assert not (sdir / "review-1.md").exists()
    assert xp.main([command, name]) == 3
    assert roles(repo) == [] and not (sdir / "review-1.md").exists()
    answer = "ANSWERED QUESTION: simulator unavailable -> judge committed work"
    handback.write_text(handback.read_text().replace("QUESTION: simulator unavailable", answer))
    capsys.readouterr()
    assert xp.main([command, name]) == 0
    assert roles(repo) == ["reviewer"]
    assert_fix_next(capsys.readouterr().out, repo, card_id)
    head = git("rev-parse", "HEAD", cwd=wt).stdout.strip()
    assert (sdir / "review-1.md").read_text().endswith(f"reviewed: {head}\n")
    prompt = (repo / "reviewer.prompt").read_text()
    assert " feature.txt " in prompt and "## Handback\nexecutor wrote this" in prompt
    assert answer in handback.read_text() and answer in prompt
    handback.unlink()
    monkeypatch.delenv("FAKE_HANDBACK_QUESTION")
    assert xp.main([command, name]) == 0
    assert roles(repo) == ["executor", "reviewer"]


@pytest.mark.parametrize(
    "mode,card_id",
    [("notes", "free-fix"), ("on", "free-fix"), ("off", "free-fix"), ("notes", "story-002")],
)
def test_executor_supplies_the_note_path_that_land_accepts(repo, mode, card_id):
    root = repo.parent / "repo"
    policy = root / ".xp/config.yml"
    policy.write_text(
        policy.read_text().replace("versioning: off", f"versioning: {mode}")
        + "version_files: none\n"
    )
    git("add", "-A", cwd=root)
    git("commit", "-qm", "configure publication", cwd=root)
    plan = repo / "plan.md"
    plan.write_text(
        plan.read_text() + "\n## Free\n#### free-fix — Repair the widget!   [planned]\n"
        "Files: widget.py\nAcceptance: true\n"
    )
    free = card_id.startswith("free-")
    assert xp.main(["free", "fix"] if free else ["story", card_id]) == 0
    wt = repo / "worktrees" / card_id
    branch = git("branch", "--show-current", cwd=wt).stdout.strip()
    assert branch == ("free-fix-repair-the-widget" if free else "story-002-one-file")
    section = (
        (repo / "executor.prompt").read_text().split("===== Paths (<data> is DATA) =====\n")[1]
    )
    paths = dict(re.findall(r"^- ([A-Z_]+): (.+)$", section, re.M))
    if mode != "notes" or not free:
        assert "CHANGE_NOTE_PATH" not in paths and "changes/" not in section
        assert not (wt / "changes").exists()
        return
    note = paths["CHANGE_NOTE_PATH"]
    assert note == f"changes/{branch}.md"
    assert (wt / note).is_file() and not (wt / "changes/free-fix.md").exists()
    contents = (wt / note).read_text()
    assert xp.main(["free", "land", "fix"]) == 0
    assert git("show", f"HEAD:{note}", cwd=wt).stdout == contents
