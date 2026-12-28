"""A story's stages as an idempotent walk: the files under <data>/stories/<id>/ are the state,
so a re-run does exactly what is missing and a deleted file re-runs its stage."""

import re
from collections.abc import Iterable
from pathlib import Path

from xpcore import bundle, cards, config, gitx, hooks, launch, release, session, shared
from xpcore.config import fail

REVIEW = re.compile(r"review-(\d+)\.md")
SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
QUESTION = re.compile(r"\W*QUESTION(?:\s*\(lead\))?\W*(?::|$)")
QUESTION_ANSWER = "ANSWERED QUESTION: <question> -> <ruling>"
REVIEWED = re.compile(r"^reviewed: ([0-9a-f]{40})\s*$", re.M)


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-")


def branch_name(card: cards.Card) -> str:
    s = slug(card.title)
    return card.id if card.id.endswith(s) else f"{card.id}-{s}"


def story_dir(card_id: str) -> Path:
    return config.data_root() / "stories" / card_id


def worktree_record(card_id: str) -> Path:
    return story_dir(card_id) / "worktrees.before"


def worktree(card_id: str) -> Path:
    return config.data_root() / "worktrees" / card_id


def _read(path: Path | None) -> str:
    return path.read_text() if path and path.is_file() else ""


def reviews(sdir: Path) -> list[tuple[int, Path]]:
    found = ((int(m[1]), p) for p in sdir.glob("review-*.md") if (m := REVIEW.fullmatch(p.name)))
    return sorted(found)


def reviewed_sha(review: Path) -> str:
    """The HEAD the review's round ended on; "" covers nothing. Not the file's mtime: a
    lead who annotates the review after committing would hide that commit."""
    found = REVIEWED.findall(_read(review))
    return found[-1] if found else ""


def stamp(path: Path, sha: str) -> None:
    path.write_text(path.read_text().rstrip("\n") + f"\nreviewed: {sha}\n")


def last_reviewed(paths: Iterable[Path]) -> str:
    return next((sha for p in reversed(list(paths)) if (sha := reviewed_sha(p))), "")


def reviewed(sdir: Path, wt: Path) -> bool:
    if not wt.is_dir():
        return False
    head = gitx.head(wt)
    return any(reviewed_sha(p) == head for _, p in reviews(sdir))


def committed(wt: Path, base: str) -> bool:
    if not wt.is_dir():
        return False
    return bool(gitx.log_range(review_fork(base, wt), "HEAD", cwd=wt))


def card_changes(card: cards.Card) -> str:
    """The card's diff against its text at spawn. A change is shown to the reviewer and the
    merge, never refused; deleting card.md re-baselines."""
    spawned = story_dir(card.id) / "card.md"
    return cards.changes(spawned.read_text(), card.text) if spawned.is_file() else ""


def questions(sdir: Path) -> list[tuple[Path, str]]:
    return [
        (source, line.strip())
        for source in (sdir / "plan.md", sdir / "plan-review.md", sdir / "handback.md")
        for line in _read(source).splitlines()
        if QUESTION.match(line)
    ]


def stages(card: cards.Card, sdir: Path, wt: Path, base: str) -> list[str]:
    # The worktree counts as made only once setup has passed in it: a killed setup
    # leaves the directory behind, and agents must not start in an unbootstrapped checkout.
    todo = [] if (sdir / "setup.ok").is_file() and wt.is_dir() else ["worktree"]
    if len(card.files) > 1:  # a single-file card's net is the diff review alone
        if not (sdir / "plan.md").is_file():
            todo.append("planner")
        if not (sdir / "plan-review.md").is_file():
            todo.append("plan-reviewer")
    if "plan-reviewer" not in todo and questions(sdir):
        return [*todo, "question"]
    if not (sdir / "handback.md").is_file() or not committed(wt, base):
        todo.append("executor")
    if not reviewed(sdir, wt):
        todo.append("reviewer")
    return todo


def base_for(card_id: str) -> str:
    if card_id.startswith("free-"):
        return config.trunk()
    if branch := config.sprint_branch():
        return branch
    config.refuse(f"no sprint branch is recorded for {card_id}; run xp.py sprint open <id> first")


def commands(card_id: str) -> tuple[str, str]:
    if card_id.startswith("free-"):
        name = card_id.removeprefix("free-")
        return f"xp.py free {name}", f"xp.py free land {name}"
    return f"xp.py story {card_id}", f"xp.py story land {card_id}"


def run(role: str, card: cards.Card, text: str, wt: Path, log_id: str, override: str = ""):
    print(f"{card.id}: running {role} in {wt}")
    proc = launch.run_agent(role, text, wt, log_id, override=override)
    if proc.returncode != 0:
        fail(
            f"{role} exited {proc.returncode}; read {hooks.log_path(log_id)}, then run "
            f"{commands(card.id)[0]} again"
        )
    print(f"{card.id}: {role} done; log {hooks.log_path(log_id)}")
    return proc


def expect(path: Path, role: str, log_id: str, card_id: str) -> None:
    if not path.is_file():
        fail(
            f"{role} wrote no {path}; read {hooks.log_path(log_id)}, then run "
            f"{commands(card_id)[0]} again"
        )


def plan_stage(card: cards.Card, sdir: Path, wt: Path) -> None:
    plan, log_id = sdir / "plan.md", f"{card.id}-planner"
    # A new plan voids the old review. Not mtimes: executors and leads edit plan.md too.
    (sdir / "plan-review.md").unlink(missing_ok=True)
    text = bundle.prompt("planner", card=card, paths=dict(CARD_ID=card.id, PLAN_PATH=str(plan)))
    run("planner", card, text, wt, log_id)
    expect(plan, "planner", log_id, card.id)
    print(f"{card.id}: plan at {plan}")


def plan_review_stage(card: cards.Card, sdir: Path, wt: Path) -> None:
    plan, review, log_id = sdir / "plan.md", sdir / "plan-review.md", f"{card.id}-plan-reviewer"
    text = bundle.prompt(
        "plan-reviewer",
        card=card,
        plan=_read(plan),
        paths=dict(CARD_ID=card.id, PLAN_PATH=str(plan), FINDINGS_PATH=str(review)),
    )
    run("plan-reviewer", card, text, wt, log_id)
    expect(review, "plan reviewer", log_id, card.id)
    print(f"{card.id}: plan review at {review}")


def execute_stage(card: cards.Card, sdir: Path, wt: Path, base: str) -> None:
    handback, log_id = sdir / "handback.md", f"{card.id}-executor"
    latest = reviews(sdir)[-1][1] if reviews(sdir) else None
    findings = "\n\n".join(t for t in (_read(sdir / "plan-review.md"), _read(latest)) if t)
    named = dict(CARD_ID=card.id, HANDBACK_PATH=str(handback))
    if card.id.startswith("free-") and release.versioning() == "notes":
        named["CHANGE_NOTE_PATH"] = release.NOTE.format(gitx.current_branch(wt))
    text = bundle.prompt(
        "executor",
        card=card,
        plan=_read(sdir / "plan.md"),
        findings=findings,
        paths=named,
    )
    try:
        proc = run("executor", card, text, wt, log_id, override=card.executor)
    except SystemExit:
        handback.unlink(missing_ok=True)  # the file says the stage finished; it did not
        raise
    if gitx.is_dirty(wt):
        config.refuse(
            f"the executor left uncommitted changes in {wt}; commit or discard them there"
            f" (git -C {wt} status), then run {commands(card.id)[0]} again"
        )
    if not committed(wt, base):
        handback.unlink(missing_ok=True)
        fail(
            f"the executor committed nothing; read {hooks.log_path(log_id)}, then fix the card or"
            f" plan and run {commands(card.id)[0]} again"
        )
    if not handback.is_file():
        print(f"warning: the executor wrote no {handback}; its final answer stands in")
        handback.write_text((proc.stdout or "(the executor wrote no handback)").rstrip() + "\n")


def review_fork(base: str, wt: Path) -> str:
    remote = [f"origin/{base}"] if gitx.ref_exists(f"origin/{base}", wt) else []
    return gitx.git("merge-base", "HEAD", base, *remote, cwd=wt)


def review_round(card: cards.Card, sdir: Path, wt: Path, base: str) -> Path:
    number = max((n for n, _ in reviews(sdir)), default=0) + 1
    review, log_id = sdir / f"review-{number}.md", f"{card.id}-reviewer-{number}"
    fork, head = review_fork(base, wt), gitx.head(wt)
    extra = (
        f"{gitx.range_map(fork, head, wt)}"
        f"\n\n## Handback\n{_read(sdir / 'handback.md') or '(none)'}"
        f"\n\n## Card changes since spawn\n{card_changes(card) or '(none)'}"
    )
    text = bundle.prompt(
        "reviewer",
        card=card,
        plan=_read(sdir / "plan.md"),
        extra=extra,
        angle=(config.plugin_root() / "angles" / "test-vacuity.md").read_text()
        if card.id.startswith("free-")
        else "",
        paths=dict(CARD_ID=card.id, FINDINGS_PATH=str(review)),
    )
    run("reviewer", card, text, wt, log_id)
    expect(review, "reviewer", log_id, card.id)
    # The reviewer may commit fixes after writing; those commits are its own reviewed work.
    stamp(review, gitx.head(wt))
    print(f"{card.id}: review at {review}")
    print("\n".join(review.read_text().splitlines()[:40]))
    if commits := gitx.log_range(head, gitx.head(wt), cwd=wt):
        print(f"reviewer commits:\n{commits}")
        print(f"the lead's to accept, change or revert in {wt}")
    return review


def walk(card: cards.Card, base: str, dry: bool) -> int:
    if card.status not in ("planned", "in-progress"):
        config.refuse(
            f"{card.id} is [{card.status}]; only planned or in-progress cards run;"
            f" set its status in {cards.plan_path()} first"
        )
    hooks.check_acceptance(card.id, card.acceptance)
    sdir, wt = story_dir(card.id), worktree(card.id)
    rerun, _ = commands(card.id)
    if dry:
        print(f"{card.id}: would run {', '.join(stages(card, sdir, wt, base)) or 'nothing'}")
        if len(card.files) <= 1:
            print(f"{card.id}: one file: no planner or plan reviewer; the diff review is its net")
        return 0
    root = config.repo_root()
    if gitx.is_dirty(root):
        config.refuse(
            f"{root} has uncommitted changes the story's worktree would not see; commit or"
            f" stash them (see `git status`), then run {rerun} again"
        )
    sdir.mkdir(parents=True, exist_ok=True)
    if card.status == "planned":
        cards.set_status(card.id, "in-progress")
        print(f"{card.id}: [in-progress]")
        card = cards.find_card(card.id)
    shared.sync(card)  # every run, so a start whose sync refused republishes on its rerun
    if not (spawned := sdir / "card.md").is_file():
        spawned.write_text(card.text)
    ran = []
    while todo := stages(card, sdir, wt, base):
        stage = todo[0]
        if stage in ran:
            fail(f"{stage} ran and its file is still missing or stale in {sdir}; read its log")
        if stage == "question":
            print(f"{card.id}: unanswered questions:")
            pending = questions(sdir)
            print("\n".join(f"  {source}: {q}" for source, q in pending))
            if any(source.name == "handback.md" for source, _ in pending):
                print(
                    f"next: clear the block, then delete {sdir / 'handback.md'} to re-run"
                    " the executor when the work is unfinished; or rewrite the line in"
                    f" {sdir / 'handback.md'} as `{QUESTION_ANSWER}`"
                    " to review only when the committed part should be judged as it stands;"
                    f" then run {rerun} again"
                )
            if any(source.name != "handback.md" for source, _ in pending):
                print(
                    "next: answer it in the card or in the file named with it, then rewrite"
                    f" the line in that file as `{QUESTION_ANSWER}` to execute, or delete"
                    f" {sdir / 'plan-review.md'} to have the plan re-reviewed,"
                    f" and run {rerun} again"
                )
            return 3
        if stage == "worktree":
            branch = branch_name(card)
            existed = gitx.ref_exists(f"refs/heads/{branch}", root)
            # An existing worktree (a killed setup, or one made before setup was set) may
            # hold uncommitted work: a red setup removes only what this attempt made.
            made = not wt.is_dir()
            if made:
                worktree_record(card.id).write_text("\n".join(gitx.worktree_paths(root)))
                gitx.worktree_add(wt, branch, base, cwd=root)
            log_id = hooks.slot_id("spawn", card.id)
            line, rc = hooks.project_command("spawn", wt, card.id)
            if rc:
                if made:
                    gitx.worktree_remove(wt, cwd=root)
                if made and not existed:
                    gitx.git("branch", "-D", branch, cwd=root)
                config.refuse(
                    f"worktree_setup `{line}` exited {rc} in {wt}{'; removed it' if made else ''};"
                    f" read {hooks.log_path(log_id)}, fix the command and run {rerun} again"
                )
            (sdir / "setup.ok").touch()
            print(f"{card.id}: worktree {wt} on {branch} from {base}")
        elif stage == "planner":
            plan_stage(card, sdir, wt)
        elif stage == "plan-reviewer":
            plan_review_stage(card, sdir, wt)
        elif stage == "executor":
            execute_stage(card, sdir, wt, base)
        else:
            review_round(card, sdir, wt, base)
        ran.append(stage)
        card = cards.find_card(card.id)  # agents edit the card in place
    done = ", ".join(p.name for p in sorted(sdir.iterdir())) or "nothing"
    print(f"{card.id}: {'ran ' + ', '.join(ran) if ran else 'nothing missing'}; on disk: {done}")
    review_next(card.id, f"the newest review in {sdir}")
    return 0


def review_next(card_id: str, review: str) -> None:
    print(
        f"next: judge every finding under JUDGMENT in {review}:"
        f" fix findings with commits in {worktree(card_id)}, drop with a reason,"
        " or xp.py debt under both bars"
    )
    print("next: unmet ACs and lead-reserved choices are the lead's, with the human where needed")
    print(
        f"next: apply or reject every card change proposed in {story_dir(card_id) / 'handback.md'},"
        f" editing {cards.plan_path()} for accepted changes before land;"
        f" then {commands(card_id)[1]}"
    )
    print(
        "next: commits after the review are listed as unreviewed;"
        " a fix made after review names its finding and the mutation it observed red"
        " in the commit body;"
        f" xp.py story review {card_id} is optional; delete {story_dir(card_id) / 'handback.md'}"
        " to re-run the executor only for a finding needing a fresh implementation"
    )


def cmd_story(args) -> int:
    card = cards.find_card(args.id)
    hooks.check_files(card)
    return walk(card, base_for(card.id), args.dry_run)


def cmd_story_review(args) -> int:
    card = cards.find_card(args.id)
    wt = worktree(card.id)
    if card.status != "in-progress" or not wt.is_dir():
        config.refuse(f"{card.id} has no story in flight; run {commands(card.id)[0]} first")
    base = base_for(card.id)
    if args.dry_run:
        fork = review_fork(base, wt)
        print(f"{card.id}: would run the reviewer over {fork}..{gitx.head(wt)} in {wt}")
        return 0
    review = review_round(card, story_dir(card.id), wt, base)
    review_next(card.id, str(review))
    return 0


def cmd_free(args) -> int:
    name = args.id.removeprefix("free-")
    if not SLUG.fullmatch(name):
        config.refuse(f"free slug {args.id!r} is not lowercase-hyphenated; retype it, e.g. fix-x")
    card_id = f"free-{name}"
    heading = f"#### {card_id} — {name}   [planned]"
    if args.dry_run and card_id not in {c.id for c in cards.read_cards()}:
        print(f"{card_id}: would mint `{heading}` under ## Free in {cards.plan_path()}")
        return walk(cards.Card(card_id, name, "planned", [heading]), config.trunk(), True)
    if cards.mint_free(card_id, heading):
        print(f"{card_id}: minted under ## Free in {cards.plan_path()}")
        session.print_milestones()
        if not (config.repo_root() / ".xp" / "milestones.md").is_file():
            template = config.plugin_root() / "templates" / "milestones.md"
            print(f"no .xp/milestones.md: copy {template} there; fill goals and Measures")
        choice = (
            f" here or xp.py card publish {card_id} if you will not run it now"
            if config.github_issues()
            else ""
        )
        print(
            "next: write Context, Measure, AC, Files and Acceptance under it,"
            f" then run xp.py free {name}{choice}"
        )
        return 0
    card = cards.find_card(card_id)
    hooks.check_files(card)
    return walk(card, config.trunk(), args.dry_run)
