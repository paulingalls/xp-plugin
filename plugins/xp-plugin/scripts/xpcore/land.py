import json
import os
import shlex
import shutil
import subprocess
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from xpcore import cards, gitx, hooks, release, shared, story
from xpcore.config import data_root, fail, refuse, sprint_branch, trunk


def lead_tree() -> Path:
    """The main worktree, wherever this runs from: it is the tree that holds the target."""
    return Path(next(iter(gitx.worktree_paths())))


def worktree_of(card: cards.Card) -> tuple[Path, str]:
    path = story.worktree(card.id)
    if not path.is_dir():
        refuse(f"no worktree at {path}; run `xp.py story {card.id}` (or free) to create it")
    branch = gitx.current_branch(path)
    if not branch:
        refuse(f"{path} is on a detached HEAD; switch it back to the story branch")
    return path, branch


def merge_body(card: cards.Card, branch: str, base: str, cwd) -> str:
    sdir = story.story_dir(card.id)
    lines = [f"{card.id}: {card.title}", ""]
    lines += [f"- {p.name}" for _, p in story.reviews(sdir)] or ["- no review files"]
    if story.card_changes(card):
        lines.append("- card changed since spawn")
    seen = story.last_reviewed(p for _, p in story.reviews(sdir))
    if line := unreviewed_range(branch, base, seen, cwd):
        lines += ["", line]
    return "\n".join(lines) + "\n"


def unreviewed_range(branch: str, base: str, seen: str, cwd) -> str:
    since = seen if seen and gitx.ref_exists(seen, cwd) else base
    candidates = gitx.git("rev-list", "--parents", branch, f"^{base}", f"^{since}", cwd=cwd)
    for row in candidates.splitlines():
        commit, *parents = row.split()
        if len(parents) == 2 and gitx.git("rev-parse", f"{commit}^{{tree}}", cwd=cwd) == gitx.git(
            "merge-tree", "--write-tree", *parents, cwd=cwd, check=False
        ):
            continue
        tip = gitx.git("rev-parse", branch, cwd=cwd)
        return f"unreviewed: {since[:10]}..{tip[:10]} ^{base[:10]}"
    return ""


def merged_by(branch: str, target: str, cwd) -> str:
    """The merge on `target` whose later parent is `branch`'s tip, or "". Not mere ancestry:
    a branch with no commits is an ancestor of its target too."""
    tip = gitx.git("rev-parse", branch, cwd=cwd)
    merges = gitx.git("rev-list", "--merges", "--parents", f"{tip}..{target}", cwd=cwd)
    return next((m[0] for m in map(str.split, merges.splitlines()) if tip in m[2:]), "")


def overlapping_files(branch: str, target: str, cwd) -> list[str]:
    base = gitx.fork_point(branch, target, cwd)
    return sorted(
        set(gitx.changed_files(base, branch, cwd)) & set(gitx.changed_files(base, target, cwd))
    )


def warn_overlap(branch: str, target: str, cwd) -> None:
    if both := overlapping_files(branch, target, cwd):
        print(f"warning: {target} also changed {', '.join(both)} since the fork")


def advise_trunk_drift(target: str, path: Path) -> None:
    try:
        main = trunk()
        if gitx.has_origin(path):
            gitx.fetch_trunk(main, path)
            main = f"origin/{main}"
        missing = f"{target}..{main}"
        count = int(gitx.git("rev-list", "--count", missing, cwd=path))
        if not count:
            return
        subjects = gitx.git("log", "-5", "--format=%s", missing, cwd=path).splitlines()
        both = overlapping_files(target, main, path)
        shown = f", newest {len(subjects)}" if count > len(subjects) else ""
        noun = "commit" if count == 1 else "commits"
        lines = [f"trunk drift: {main} has {count} {noun} {target} lacks{shown}:"]
        lines += [f"  - {subject}" for subject in subjects]
        lines += [
            f"Files both sides changed since the fork: {', '.join(both) or 'none'}",
            f"Before the next story, on {target}, run: {shlex.join(['git', 'merge', main])}",
        ]
    except gitx.GitError as exc:
        print(f"warning: trunk drift went unchecked: {exc}")
        return
    print("\n".join(lines))


def acceptance(card: cards.Card, cwd: Path, log_id: str, where: str, then: str) -> None:
    if rc := hooks.run_acceptance(card.acceptance, cwd, log_id):
        refuse(f"Acceptance exited {rc} on {where}; read {hooks.log_path(log_id)}, {then}")


def setup(path: Path, slot: str, identity: str, retry: str) -> None:
    log_id = hooks.slot_id(slot, identity)
    line, rc = hooks.project_command(slot, path, identity)
    if rc:
        refuse(f"worktree_setup `{line}` exited {rc}; read {hooks.log_path(log_id)}; {retry}")


def fetched_trunk(target: str, path: Path) -> str:
    if not gitx.has_origin(path):
        print(f"no remote named origin; using the local {target}")
        return target
    gitx.git("fetch", "origin", target, cwd=path)
    return f"origin/{target}"


def release_commit(branch: str, root: Path, main: str) -> str:
    into = fetched_trunk(main, root)
    how = gitx.merged_how(branch, into, root) if gitx.ref_exists(branch, root) else ""
    if not how:
        refuse(
            f"{branch} is not merged into {main}; merge its PR, run again; if the"
            f" PR was squash- or rebase-merged, its commits are not on {main}; this plugin"
            " supports that but prefers merge commits"
        )
    if how == "squash":
        sha = gitx.git("rev-parse", into, cwd=root)
        print(
            f"{branch} was squash-merged; using fetched tip {into} at {sha[:10]};"
            " prefer merge commits"
        )
        return sha
    # The oldest commit on trunk's first-parent line that contains the tip: the PR merge,
    # even when the remote branch gained commits the local tip lacks ("Update branch").
    tip = gitx.git("rev-parse", branch, cwd=root)
    span = f"{tip}..{into}"
    # Not one rev-list: --first-parent cuts --ancestry-path at the merge's second parent.
    holds = set(gitx.git("rev-list", "--ancestry-path", span, cwd=root).split())
    line = gitx.git("rev-list", "--first-parent", "--reverse", span, cwd=root).split()
    first = next((c for c in line if c in holds), tip)
    # A fast-forward put the tip itself on that line.
    return tip if first == tip or gitx.git("rev-parse", f"{first}^", cwd=root) == tip else first


@contextmanager
def detached(path: Path, sha: str):
    original = gitx.current_branch(path) or gitx.head(path)
    gitx.git("checkout", "--detach", sha, cwd=path)
    try:
        yield
    finally:
        gitx.git("checkout", original, cwd=path)


def recorded_close(card_id: str) -> str:
    """The merge landed.jsonl recorded for `card_id`, or "": a close that got that far and
    then failed to flip the card has no worktree left for a rerun to find. Not closes.jsonl:
    0.x wrote that name in the same data root, in another shape."""
    path = data_root() / "landed.jsonl"
    lines = path.read_text().splitlines() if path.is_file() else []
    return next((r["merge"] for r in map(json.loads, lines) if r["id"] == card_id), "")


def finish_recorded(card: cards.Card) -> int:
    cards.set_status(card.id, "done")
    print(f"finished a previous land of {card.id}: it was recorded as closed; marked done")
    return 0


def teardown(card: cards.Card, path: Path) -> None:
    log_id = hooks.slot_id("teardown", card.id)
    line, rc = hooks.project_command("teardown", path, card.id)
    if rc:
        print(
            f"warning: worktree_teardown `{line}` exited {rc}; read {hooks.log_path(log_id)};"
            " continuing"
        )


def clear_scratch(identifier):
    root = data_root() / "scratch"
    if (path := root / identifier).resolve().parent != root.resolve():
        fail(f"scratch target must be a direct child of {root}: {identifier}")
    if path.exists():
        shutil.rmtree(path)


def close(
    card: cards.Card,
    merge: str,
    path: Path,
    branch: str,
    lead: Path,
    tested_by: str | None = None,
) -> None:
    if path.exists():
        teardown(card, path)
        os.chdir(lead)
        # The worktree before the branch: git will not delete a branch a worktree has out.
        gitx.worktree_remove(path, cwd=lead)
    if branch:
        gitx.git("branch", "-D", branch, cwd=lead)
    date = datetime.now(timezone.utc).date().isoformat()
    record = {"id": card.id, "title": card.title, "merge": merge, "date": date}
    if tested_by is not None:
        record["tested_by"] = tested_by
    with open(data_root() / "landed.jsonl", "a") as out:
        out.write(json.dumps(record) + "\n")
    # Last, so a close that failed above leaves the card in progress and a rerun finishes it.
    cards.set_status(card.id, "done")


def land(card_id: str, target: str, *, pr: bool, dry_run: bool, tested_by: str | None) -> int:
    card = cards.find_card(card_id)
    if card.status != "in-progress":
        refuse(f"{card.id} is [{card.status}], not [in-progress]; only spawned work lands")
    if recorded_close(card.id):
        return finish_recorded(card)
    path, branch = worktree_of(card)
    if gitx.is_dirty(path):
        refuse(f"{path} has uncommitted changes; commit or discard them, then land")
    if not target or not gitx.ref_exists(f"refs/heads/{target}", path):
        refuse(f"target branch {target or '(none)'} does not exist; open the sprint first")
    if not card.acceptance:
        refuse(f"{card.id} has no Acceptance: line; add the command that proves its ACs")
    lead = lead_tree()
    if not pr and (gitx.current_branch(lead) != target or gitx.is_dirty(lead)):
        refuse(f"{lead} must be on {target} and clean to merge into; switch or commit there")
    if (before := story.worktree_record(card.id)).exists():
        for extra in sorted(gitx.worktree_paths(lead) - set(before.read_text().splitlines())):
            if not Path(extra).resolve().is_relative_to(story.worktree(card.id).parent.resolve()):
                print(
                    f"warning: {extra} made since this story started; check that no running"
                    f" role is using it before `git worktree remove {extra}`"
                )
    into = fetched_trunk(target, path) if pr and not dry_run else target
    base = gitx.fork_point(branch, into, path)
    if gitx.head(path) == base:
        if not pr and (merge := merged_by(branch, target, lead)):
            return finish(card, merge, path, branch, lead, dry_run)
        again = f"free {card.id.removeprefix('free-')}" if pr else f"story {card.id}"
        refuse(f"{card.id} has no commits on {branch}; run xp.py {again}")
    if pr:
        from xpcore.notes import land_version

        land_version("patch", path, branch, base, into)
    warn_overlap(branch, into, path)
    # Even a hand-integrated branch still has spawn-time resources.
    prepare = partial(setup, path, "land", card.id, "fix the command and land again")
    if dry_run:
        how = f"open a PR to {target}" if pr else f"merge into {target}"
        proof = f"run `{card.acceptance}`"
        if tested_by is not None:
            proof = f"skip Acceptance `{card.acceptance}`; Not hook-verified at land: {tested_by}"
        publish(path, branch, into, prepare if tested_by is None else None, dry_run=True)
        print(f"{proof}, then {how}")
        return 0
    body = merge_body(card, branch, base, lead)
    if tested_by is not None:
        body += f"\nNot hook-verified at land: {tested_by}\n"
    sha = publish(path, branch, into, prepare if tested_by is None else None)
    if tested_by is not None:
        print(f"warning: skipped Acceptance `{card.acceptance}`: {tested_by}")
    else:
        acceptance(card, path, hooks.slot_id("acceptance", card.id), branch, "fix, then land again")
    tree = gitx.git("rev-parse", "HEAD^{tree}", cwd=path)
    if pr:
        story.story_dir(card.id).mkdir(parents=True, exist_ok=True)
        (story.story_dir(card.id) / "tested_tree").write_text(tree + "\n")
    if diff := story.card_changes(card):
        print(f"{card.id}: card changed since spawn:\n{diff}")
    shared.sync(card)
    if pr:
        after = f"after it merges, run `xp.py free post-merge {card.id}`"
        tip = gitx.head(path)
        pull_request(branch, target, path, after, title=card.title, body=body)
        (story.story_dir(card.id) / "tip").write_text(tip + "\n")
        teardown(card, path)
        print(
            f"next: for a review fix after land, rerun the configured worktree_setup in {path},"
            f" commit, run xp.py story review {card.id}, then"
            f" xp.py free land {card.id.removeprefix('free-')} again before the PR merges"
        )
        return 0
    if gitx.git("rev-parse", target, cwd=lead) != sha:
        refuse(f"{target} moved during land; run xp.py story land {card.id} again")
    hooks.lifecycle("story-close", card.id, path)
    try:
        gitx.git("merge", "--no-ff", branch, "-m", body, cwd=lead)
    except gitx.GitError as exc:
        gitx.abort_merge(lead)  # a merge hook said no; leave the target's tree as found
        fail(f"{exc}; {target} is as it was, fix that and run xp.py story land {card.id} again")
    close(card, gitx.head(lead), path, branch, lead)
    print(f"{card.id} landed on {target}:\n{body}", end="")
    return 0


def finish(card: cards.Card, merge: str, path: Path, branch: str, lead: Path, dry: bool) -> int:
    if dry:
        print(f"would finish a previous land of {card.id}: close it after merge {merge[:10]}")
        return 0
    close(card, merge, path, branch, lead)
    print(f"finished a previous land of {card.id}: merge {merge[:10]} was in; closed it")
    return 0


def publish(path: Path, branch: str, into: str, prepare=None, *, dry_run=False) -> str:
    if dry_run:
        setup_step = "setup, " if prepare else ""
        print(f"would merge {into} into {branch}, {setup_step}push {branch}, ", end="")
        return ""
    sha = gitx.git("rev-parse", into, cwd=path)
    try:
        if conflict := gitx.merge(path, sha, "--no-edit"):
            again = f"in {path}, merge {into}, resolve, commit, then land again"
            refuse(f"{into} does not merge cleanly into {branch}:\n{conflict}\n{again}")
    finally:
        gitx.abort_merge(path)
    if prepare:
        prepare()
    held = ("ls-remote", "origin", f"refs/heads/{branch}")
    unheld = gitx.has_origin(path) and gitx.head(path) not in gitx.git(*held, cwd=path)
    # Uncaptured: a refusing pre-push hook's own output is what names the red job.
    push = ["git", "push", "-u", "origin", branch]
    if unheld and (rc := subprocess.run(push, cwd=path).returncode):
        fail(f"git push exited {rc}; the hook output above names why. Fix, commit, land again")
    return sha


def pull_request(branch: str, target: str, cwd, after: str, *, title: str, body: str) -> int:
    if not gitx.has_origin(cwd):
        print(f"no remote named origin; push {branch}, open the PR to {target} by hand, {after}")
        return 0
    content = ["--title", title, "--body", body]
    argv = ["gh", "pr", "create", "--base", target, "--head", branch, *content]
    if not shutil.which("gh"):
        print(f"gh is not on PATH; open the PR by hand: {shlex.join(argv)}\n{after}")
        return 0
    view = subprocess.run(
        ["gh", "pr", "view", branch, "--json", "state,url"], cwd=cwd, capture_output=True, text=True
    )
    if view.returncode == 0 and (found := json.loads(view.stdout))["state"] == "OPEN":
        edit = ["gh", "pr", "edit", found["url"], *content]
        if rc := subprocess.run(edit, cwd=cwd).returncode:
            fail(f"gh exited {rc} editing {found['url']}; {branch} is pushed, edit it by hand")
        print(f"{found['url']} is open and now updated; {after}")
        return 0
    if rc := subprocess.run(argv, cwd=cwd).returncode:
        fail(f"gh exited {rc}; {branch} is pushed, so open the PR by hand, then {after}")
    print(after)
    return 0


def cmd_story_land(args) -> int:
    result = land(
        args.id, sprint_branch(), pr=False, dry_run=args.dry_run, tested_by=args.tested_by
    )
    if result == 0 and not args.dry_run:
        advise_trunk_drift(sprint_branch(), lead_tree())
        rewrite_session()
    return result


def cmd_free_land(args) -> int:
    card_id = f"free-{args.id.removeprefix('free-')}"
    return land(card_id, trunk(), pr=True, dry_run=args.dry_run, tested_by=args.tested_by)


def rewrite_session() -> None:
    print(
        f"next: rewrite {data_root() / 'session.md'}: intent, surprises, tack chosen,"
        " next step; under 30 lines; leave out what the repo or GitHub already records,"
        " such as versions, caps and open PRs"
    )


def free_close_next(sha: str) -> None:
    print(
        f"next: in {lead_tree()}, switch to {trunk()}"
        f" and update it to include released merge {sha};"
        " run each milestone's Measure from the repo root and report it to the user"
    )
    rewrite_session()


def cmd_free_post_merge(args) -> int:
    card = cards.find_card(f"free-{args.id.removeprefix('free-')}")
    if card.status != "in-progress":
        refuse(f"{card.id} is [{card.status}], not [in-progress]; it was closed already")
    if sha := recorded_close(card.id):
        result = finish_recorded(card)
        shared.complete_issues([card], sha)
        free_close_next(sha)
        return result
    path = story.worktree(card.id)
    branch = gitx.current_branch(path) if path.exists() else ""
    tip_file = story.story_dir(card.id) / "tip"
    tip = branch or (tip_file.read_text().strip() if tip_file.is_file() else "")
    if not tip:
        refuse(
            f"missing recorded PR tip at {tip_file}; restore the landed PR head SHA there"
            f" and rerun xp.py free post-merge {args.id}"
        )
    if path.exists() and gitx.is_dirty(path):
        refuse(f"{path} has uncommitted changes; commit or discard them, then run again")
    lead, main = lead_tree(), trunk()
    sha = release_commit(tip, lead, main)
    from xpcore.notes import post_merge_mode

    tagged = version = ""
    if post_merge_mode(lead, sha) == "on":
        tagged = release.tag_at_head(lead, release.tree_version(lead, sha), sha)
        version = tagged.removeprefix("v") or release.version_wall("patch", lead, sha)
    tested = story.story_dir(card.id) / "tested_tree"
    tree = gitx.git("rev-parse", f"{sha}^{{tree}}", cwd=lead)
    changed = not tested.is_file() or tested.read_text().strip() != tree
    if args.tested_by is not None:
        print(f"warning: skipped Acceptance `{card.acceptance}`: {args.tested_by}")
    if args.dry_run:
        proof = (
            "rerun worktree_setup and Acceptance, " if changed and args.tested_by is None else ""
        )
        make = f"tag v{version}, " if version and not tagged else ""
        print(f"would {proof}{make}close {card.id} at {sha[:10]}")
        return 0
    if args.tested_by is None:
        if not changed:
            print(
                f"the merged tree is the one land recorded; {card.id}'s Acceptance does not rerun"
            )
        else:
            if not path.exists():
                gitx.git("worktree", "add", "--detach", str(path), sha, cwd=lead)
            switch = shlex.join(["git", "-C", str(path), "switch", "-c", card.id + "-recovery"])
            recovery = f"fix on {branch}" if branch else f"run {switch}, fix"
            with detached(path, sha):
                setup(path, "post-setup", card.id, "fix the command and run post-merge again")
                acceptance(
                    card,
                    path,
                    hooks.slot_id("post-acceptance", card.id),
                    f"{path} at {sha[:10]}",
                    f"{recovery}, review with xp.py story review {card.id}, run "
                    f"xp.py free land {args.id}, merge, then run "
                    f"xp.py free post-merge {args.id} again",
                )
    if version and not tagged:
        release.tag(version, sha)
    clear_scratch(card.id)
    close(card, sha, path, branch, lead, args.tested_by)
    shared.complete_issues([card], sha)
    print(f"{card.id} closed{release.tag_note(version)}")
    free_close_next(sha)
    return 0
