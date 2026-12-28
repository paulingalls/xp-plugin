import json
import re
import shlex
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from xpcore import bundle, cards, gitx, hooks, land, launch, release, shared
from xpcore.config import (
    clear_sprint_branch,
    data_root,
    fail,
    load_config,
    plugin_root,
    record_sprint_branch,
    refuse,
    repo_root,
    sprint_branch,
    sprint_branch_name,
    trunk,
)
from xpcore.story import QUESTION, QUESTION_ANSWER, last_reviewed, stamp

REVIEW = re.compile(r"review-(\d+)\.([\w-]+)\.md")


def sprint_dir(sprint_id) -> Path:
    return data_root() / "sprints" / str(sprint_id)


def on_branch(branch: str, root: Path) -> None:
    current = gitx.current_branch(root)
    if current != branch:
        refuse(f"{root} is on {current or 'a detached HEAD'}, not {branch}; `git switch {branch}`")
    if gitx.is_dirty(root):
        refuse(f"{root} has uncommitted changes; commit or discard them, then run again")


def agent(role: str, text: str, root: Path, log_id: str, out: Path, *, strict=False) -> Path:
    """Only callers without a strict findings-file contract may substitute stdout."""
    out.parent.mkdir(parents=True, exist_ok=True)
    result = launch.run_agent(role, text, root, log_id)
    if result.returncode:
        fail(f"{role} exited {result.returncode}; read {hooks.log_path(log_id)}")
    if not out.is_file():
        if strict:
            fail(f"{role} wrote no {out}; read {hooks.log_path(log_id)}")
        out.write_text(result.stdout + ("" if result.stdout.endswith("\n") else "\n"))
    return out


def cmd_sprint_plan(args) -> int:
    slate, root = cards.sprint_slate(args.id), repo_root()
    for card in cards.read_cards(slate):
        hooks.check_files(card)
        hooks.check_acceptance(card.id, card.acceptance)
    out = sprint_dir(args.id) / "slate-review.md"
    if args.dry_run:
        print(f"would run the slate reviewer over Sprint {args.id}'s slate into {out}")
        return 0
    out.unlink(missing_ok=True)
    text = bundle.prompt("slate-reviewer", slate=slate, paths={"FINDINGS_PATH": str(out)})
    agent("slate-reviewer", text, root, f"{sprint_branch_name(args.id)}-slate-reviewer", out)
    print(out.read_text(), end="")
    cut = f"git switch -c {sprint_branch_name(args.id)} {trunk()}"
    print(f"slate review: {out}. Correct the slate, then `{cut}`")
    return 0


def paragraph(lines: list[str]) -> list[str]:
    rest = [line.strip() for line in lines]
    while rest and not rest[0]:
        rest.pop(0)
    return rest[: rest.index("")] if "" in rest else rest


def cmd_sprint_open(args) -> int:
    branch, root, main = sprint_branch_name(args.id), repo_root(), trunk()
    cards.sprint_slate(args.id)
    on_branch(branch, root)
    tip = gitx.git("rev-parse", main, cwd=root)
    if gitx.fork_point(branch, main, root) != tip:
        refuse(f"{branch} is not cut from {main}'s head; `git rebase {main}` it, then open")
    review = sprint_dir(args.id) / "slate-review.md"
    lines = review.read_text().splitlines() if review.exists() else []
    questions = []
    for i, line in enumerate(lines):
        if QUESTION.match(line):
            text = line.strip()
            if text.strip(" *-:") == "QUESTION":  # bare: the next paragraph is its question
                text = "QUESTION: " + " ".join(paragraph(lines[i + 1 :]))
            questions.append(text)
    if questions:
        refuse(
            f"{review} holds unanswered questions:\n"
            + "\n".join(questions)
            + "\nask the human (a flat reading is the lead's own call); "
            "record the ruling in the card as `Lead decisions (slate review, <date>):`; "
            f"rewrite the line in {review} as `{QUESTION_ANSWER}`, "
            f"then run `xp.py sprint open {args.id}` again"
        )
    if args.dry_run:
        print(f"would record {branch} as the open sprint branch")
        return 0
    recorded = sprint_branch()
    if recorded and recorded != branch:
        refuse(f"sprint branch {recorded} is still open; land it (xp.py sprint post-merge) first")
    for card in cards.read_cards(cards.sprint_slate(args.id)):
        shared.sync(card)
    hooks.lifecycle("sprint-open", args.id, root)
    record_sprint_branch(branch)
    print(f"Sprint {args.id} open on {branch}; spawn its stories with `xp.py story <id>`")
    return 0


def review_files(folder: Path) -> list[tuple[int, Path]]:
    found = [
        (int(m[1]), p) for p in folder.glob("review-*.*.md") if (m := REVIEW.fullmatch(p.name))
    ]
    return sorted(found, key=lambda item: (item[0], item[1].stem.endswith(".fixes"), item[1]))


def next_round(folder: Path) -> int:
    return max((n for n, _ in review_files(folder)), default=0) + 1


# Small fix passes rarely hide a silent defect, and a review of one mostly returns noise: under
# this size the commits stay the lead's to read. A test file the pattern misses is counted; a
# production path named like a test is not.
FIXES_REVIEW_AT = 150
UNCOUNTED = re.compile(
    r"(^|[/_.-])(tests?|specs?|e2e|fixtures?|benches|__snapshots__)([/_.-]|$)|conftest|\.mdx?$"
)


def fix_lines(before: str, tip: str, root: Path) -> int:
    """Lines added plus deleted outside tests and Markdown, summed per commit in the range."""
    rows = gitx.git("log", "--numstat", "--format=", f"{before}..{tip}", cwd=root).splitlines()
    counted = (r.split("\t") for r in rows if r and not UNCOUNTED.search(r.split("\t")[2]))
    return sum(int(a) + int(d) for a, d, _ in counted if a != "-")


def summarize(paths: list[Path]) -> None:
    for path in paths:
        body = [ln for ln in path.read_text().splitlines() if ln.strip()]
        print(f"{path}: {len(body)} lines; {body[0] if body else 'empty'}")


def cmd_sprint_review(args) -> int:
    branch, root, main = sprint_branch_name(args.id), repo_root(), trunk()
    on_branch(branch, root)
    angles = sorted((plugin_root() / "angles").glob("*.md"))
    if not angles:
        refuse(f"no angle files in {plugin_root() / 'angles'}; reinstall the plugin")
    base = gitx.fork_point("HEAD", land.fetched_trunk(main, root), root)
    if not gitx.changed_files(base, "HEAD", root):
        refuse(f"{branch} has no changes since {base}; land stories on it first")
    folder = sprint_dir(args.id)
    n = next_round(folder)
    outs = {a: folder / f"review-{n}.{a.stem}.md" for a in angles}
    if args.dry_run:
        print(f"would review {base}..{branch} by {', '.join(a.stem for a in angles)}, then fix")
        return 0
    triage = (load_config().get("roles") or {}).get("angle-triage") or ""
    angle_head = gitx.head(root)
    slate, extra = cards.sprint_slate(args.id), gitx.range_map(base, angle_head, root)

    def review(angle: Path) -> Path:
        context, cleared = extra, False
        if triage and angle.stem == "security":
            decision = folder / f"triage-{n}.security.md"
            decision.unlink(missing_ok=True)
            text = bundle.prompt(
                "angle-triage",
                slate=slate,
                angle=angle.read_text(),
                extra=extra,
                paths={"FINDINGS_PATH": str(decision)},
            )
            agent("angle-triage", text, root, f"{branch}-triage-{n}-security", decision)
            answer = decision.read_text()
            cleared = answer.split("\n", 1)[0] == "CLEAR"
            if cleared:
                decision.replace(outs[angle])
            else:
                context += f"\n\n## Triage sites\n{answer}\n\nEnd triage sites."
        if not cleared:
            text = bundle.prompt(
                "angle-reviewer",
                slate=slate,
                angle=angle.read_text(),
                extra=context,
                paths={"FINDINGS_PATH": str(outs[angle])},
            )
            agent("angle-reviewer", text, root, f"{branch}-reviewer-{n}-{angle.stem}", outs[angle])
        out = outs[angle]
        stamp(out, angle_head)
        return out

    with ThreadPoolExecutor(max_workers=len(angles)) as pool:
        try:
            written = list(pool.map(review, (a for a in angles if a.stem != "test-vacuity")))
        except BaseException:
            launch.kill_live()
            raise
    for angle in angles:
        if angle.stem == "test-vacuity":
            written.append(review(angle))
    if gitx.is_dirty(root):
        refuse(
            f"the angle reviewers left uncommitted changes in {root};"
            f" inspect and commit or discard them (git -C {root} status),"
            f" then run xp.py sprint review {args.id} again"
        )
    findings = "\n\n".join(f"## {p.name}\n\n{p.read_text()}" for p in written)
    extra = f"You are on {branch} at {root}. Fix what these findings warrant and commit."
    handback, log_id = folder / f"handback-{n}.md", f"{branch}-fixer-{n}"
    paths = {"HANDBACK_PATH": str(handback)}
    text = bundle.prompt("fixer", slate=slate, findings=findings, extra=extra, paths=paths)
    before = gitx.head(root)
    result = launch.run_agent("fixer", text, root, log_id)
    tip = gitx.head(root)
    summarize(written)
    print(f"handback: {handback}{'' if handback.is_file() else ' (not written)'}")
    if commits := gitx.log_range(before, tip, root):
        print(f"fixer commits:\n{commits}")
    if gitx.is_dirty(root):
        refuse(
            f"the fixer left uncommitted changes in {root}; commit or discard them there"
            f" (git -C {root} status), read {hooks.log_path(log_id)}, judge what it left"
            f" open, then run xp.py sprint land {args.id}"
        )
    if result.returncode:
        print(f"failed: the fixer exited {result.returncode}; read {hooks.log_path(log_id)}")
        return 1
    lines = fix_lines(angle_head, tip, root) if commits else 0
    if commits and lines < FIXES_REVIEW_AT:
        print(f"no fixes review: {lines} lines outside tests and Markdown; read the fixer commits")
    if lines >= FIXES_REVIEW_AT:
        out = folder / f"review-{n}.fixes.md"
        extra = (
            f"You are on {branch} at {root}; commit any reviewer-owned fixes here.\n\n"
            f"{gitx.range_map(angle_head, tip, root)}\n\n## Handback\n"
            + (handback.read_text() if handback.is_file() else "(none)")
        )
        text = bundle.prompt(
            "reviewer", slate=slate, extra=extra, paths={"FINDINGS_PATH": str(out)}
        )
        agent("reviewer", text, root, f"{branch}-reviewer-{n}-fixes", out, strict=True)
        stamp(out, gitx.head(root))
        summarize([out])
    print(f"fixer done; judge what it left open, then `xp.py sprint land {args.id}`")
    return 0


def green_hook(root: Path, log_id: str) -> None:
    if rc := hooks.run_sprint_hook(root, log_id):
        refuse(f"the sprint hook exited {rc}; read {hooks.log_path(log_id)}, fix, run again")


def no_open_cards(sprint_id) -> None:
    slate = cards.read_cards(cards.sprint_slate(sprint_id))
    if open_cards := [c.id for c in slate if c.status == "in-progress"]:
        refuse(f"{', '.join(open_cards)} still in-progress; land or retire them, then run again")


def cmd_sprint_land(args) -> int:
    branch, root, main = sprint_branch_name(args.id), repo_root(), trunk()
    on_branch(branch, root)
    no_open_cards(args.id)
    into = main if args.dry_run else land.fetched_trunk(main, root)  # before the wall reads tags
    from xpcore.notes import land_version

    base = gitx.fork_point(branch, into, root)
    version = land_version("minor", root, branch, base, into)
    command = shlex.join(hooks.sprint_hook(root))
    if args.dry_run:
        proof = "run the sprint hook"
        if args.tested_by is not None:
            proof = f"skip sprint hook `{command}`; Not hook-verified at land: {args.tested_by}"
        print(f"would merge {main}, push {branch}, {proof}, open a PR")
        return 0
    name = f"Release v{version}" if version else f"Sprint {args.id}"
    after = f"{name} is ready; after it merges, switch to any other branch and run"
    reviews = review_files(sprint_dir(args.id))
    body = f"{name}.\n\nReviews:\n" + "".join(f"- {p.name}\n" for _, p in reviews)
    # Only files the review writes are evidence: a lead's own review-<n>.*.md may quote a stamp.
    wrote = {a.stem for a in (plugin_root() / "angles").glob("*.md")} | {"fixes"}
    seen = last_reviewed(p for _, p in reviews if REVIEW.fullmatch(p.name)[2] in wrote)
    if line := land.unreviewed_range(branch, base, seen, root):
        body += f"\n{line}\n"
    if args.tested_by is not None:
        body += f"\nNot hook-verified at land: {args.tested_by}\n"
    after += f" `xp.py sprint post-merge {args.id}`"
    land.integrate(root, branch, into, gitx.git("rev-parse", into, cwd=root))
    land.push(branch, root)
    if args.tested_by is not None:
        print(f"warning: skipped sprint hook `{command}`: {args.tested_by}")
    else:
        green_hook(root, hooks.slot_id("suite", args.id))
    land_json = sprint_dir(args.id) / "land.json"
    land_json.parent.mkdir(parents=True, exist_ok=True)
    tree = gitx.git("rev-parse", "HEAD^{tree}", cwd=root)
    land_json.write_text(json.dumps({"tested_tree": tree, "version": version}) + "\n")
    land.pull_request(branch, main, root, after, title=f"Sprint {args.id}", body=body)
    return 0


def delete_slate_branches(slate, branch, root):
    if not slate:
        return
    refs = [f"refs/remotes/origin/{c.id}{suffix}" for c in slate for suffix in ("", "-*")]
    try:
        names = gitx.git(
            "for-each-ref", f"--merged={branch}", "--format=:%(refname:lstrip=3)", *refs, cwd=root
        ).splitlines()
        if names:
            # Publishes no commits; otherwise lefthook runs the whole pre-push suite.
            gitx.git("push", "--no-verify", "--force-with-lease", "origin", *names, cwd=root)
    except gitx.GitError as exc:
        print(f"warning: release already happened; could not delete slate branches: {exc}")


def cmd_sprint_post_merge(args) -> int:
    branch, root, main = sprint_branch_name(args.id), repo_root(), trunk()
    if gitx.current_branch(root) == branch:
        refuse(f"{root} has {branch} checked out; switch to any other branch, run again")
    sha = land.release_commit(branch, root, main)
    from xpcore.notes import post_merge_mode

    mode = post_merge_mode(root, sha)
    no_open_cards(args.id)
    land_json = sprint_dir(args.id) / "land.json"
    if not land_json.is_file():
        refuse(f"no {land_json}; run `xp.py sprint land {args.id}` first")
    landed = json.loads(land_json.read_text())
    tested = landed["tested_tree"]
    tagged = version = ""
    if mode == "on":
        named = (
            release.tree_version(root, sha)
            if release.version_files()
            else landed.get("version", "")
        )
        tagged = release.tag_at_head(root, named, sha)
        version = tagged.removeprefix("v") or release.version_wall("minor", root, sha)
    changed = not tagged and gitx.git("rev-parse", f"{sha}^{{tree}}", cwd=root) != tested
    if (
        changed
        and args.tested_by is None
        and (gitx.current_branch(root) != main or gitx.is_dirty(root))
    ):
        refuse(
            f"the merged tree changed; rerunning the sprint hook needs {root} on {main}"
            ' and clean, or supply --tested-by "<reason>" with external evidence'
        )
    if args.tested_by is not None:
        print(
            f"warning: skipped sprint hook `{shlex.join(hooks.sprint_hook(root))}`: "
            f"{args.tested_by}"
        )
    if args.dry_run:
        rerun = "rerun the sprint hook, " if changed and args.tested_by is None else ""
        make = f"tag v{version}, " if version and not tagged else ""
        print(f"would {rerun}{make}write release.json, delete {branch}")
        return 0
    if tagged:
        print(f"{tagged} already marks merge {sha[:10]}; finishing its release")
    elif changed and args.tested_by is None:
        print(f"{main}'s tree differs from what land recorded; running the sprint hook")
        with land.detached(root, sha):
            green_hook(root, hooks.slot_id("suite", args.id))
    elif args.tested_by is None:
        print("the merged tree is the one land recorded; the sprint hook does not rerun")
    if not tagged:
        hooks.lifecycle("sprint-close", args.id, root)
    if version and not tagged:
        release.tag(version, sha)
    if not (sprint_dir(args.id) / "release.json").is_file():
        release.write_release_record(args.id, version, sha, args.tested_by)
    slate = cards.read_cards(cards.sprint_slate(args.id))
    delete_slate_branches(slate, branch, root)
    gitx.git("branch", "-D", branch, cwd=root)
    clear_sprint_branch()
    from xpcore import retro

    shared.complete_issues(
        [card for card in slate if card.status == "done"],
        sha,
        [card for card in slate if card.status == "retired"],
    )
    # Last: the seat has no wall clock, and an interrupt inside it must not strand issue
    # completion, which cannot rerun once the branch is gone.
    retro.cmd_retro(args)
    print(f"Sprint {args.id} released{release.tag_note(version)}")
    return 0
