```
╔═════════════════════════════════════════════════════════════════════════════════════╗
║                                                                                     ║
║    ██   ██  ██████           ██████   ██       ██    ██   ██████   ██  ███    ██    ║
║     ██ ██   ██   ██          ██   ██  ██       ██    ██  ██        ██  ████   ██    ║
║      ███    ██████   █████   ██████   ██       ██    ██  ██   ███  ██  ██ ██  ██    ║
║     ██ ██   ██               ██       ██       ██    ██  ██    ██  ██  ██  ██ ██    ║
║    ██   ██  ██               ██       ███████   ██████    ██████   ██  ██   ████    ║
║                                                                                     ║
╟─────────────────────────────────────────────────────────────────────────────────────╢
║                        extreme programming for coding agents                        ║
║                          plan → review → do → review → land                         ║
╚═════════════════════════════════════════════════════════════════════════════════════╝
```

**Your agent writes the code. A different model, with none of its context, tells it what it got wrong.**

xp-plugin runs Claude Code and Codex as an Extreme Programming team. A card names an
outcome and the command that proves it. A planner plans it, and a fresh agent attacks the
plan before any code exists. An executor builds it in its own git worktree, and a
reviewer, ideally from another model family, attacks the diff before it lands. Your git
hooks run your tests, the card's Acceptance line proves the outcome, and everything else
is judgment, guided by five [values](plugins/xp-plugin/VALUES.md) rather than a wall of gates.

- **Cross-family review.** Any seat runs on either harness, so Codex can build what Claude
  reviews, and the reverse. A reviewer that shares the author's priors agrees with it for
  the same reasons.
- **Proof, not promises.** A card lands only when its Acceptance command passes on the
  integrated branch, published before proof when origin exists, or the lead records why
  it skipped the run. A bug is filed with a command that fails and resolved with one
  that passes.
- **Built by itself.** This repository is developed under the plugin it ships. Its
  sprints, cross-family reviews and retros are the plugin's own; the
  [changelog](CHANGELOG.md) records each release they produced.
- **Small on purpose.** At most 4,000 lines of stdlib-only Python, comments aside, held
  there by a ratchet.
  It reached 13,486 lines by answering each failure with a new gate; v1 cut it back by
  deleting mechanisms instead ([the plan](docs/PLAN-v1.md)).

## How it works

Every scope runs the same loop: plan, review the plan, do, review the diff, land.

| Scope | Plan | Do | Diff reviewed | Lands on |
|---|---|---|---|---|
| story | one card | executor in a worktree | story branch since fork | sprint branch |
| sprint | the slate | its stories | sprint branch since trunk | trunk, tagged |
| free | one card | executor in a worktree | branch since trunk | trunk, patch tag |

You, or your lead agent, judge every finding: fix it, drop it with a reason, or file debt.
A sprint review sends one fresh reviewer per angle over the whole sprint
([design](plugins/xp-plugin/angles/design.md), [security](plugins/xp-plugin/angles/security.md),
[state and lifecycle](plugins/xp-plugin/angles/state-lifecycle.md), and
[test vacuity](plugins/xp-plugin/angles/test-vacuity.md), which mutates code to find checks
that cannot fail and runs alone after the others), then one fix pass. If that pass
commits, one independent reviewer reads those commits. The release PR names any
range left unreviewed. After the release
merges, a retro agent files the lessons it proposes, and closing those issues feeds the
next retro.

The plugin installs a single SessionStart hook. It injects the
[values](plugins/xp-plugin/VALUES.md), [judgment](plugins/xp-plugin/JUDGMENT.md),
[process](plugins/xp-plugin/PROCESS.md) and your project's constraints, and prints the
`recover` command that restores state from disk.

## Install

Requires Python 3.11+ and git, on macOS or Linux. Release PRs use an authenticated `gh`
CLI (`gh auth login`). GitHub issue features need `gh` and
[gitleaks](https://github.com/gitleaks/gitleaks) only with `github_issues: on`; otherwise
bug and debt records stay local. The scaffolded secret-scanning git hooks need gitleaks
on their own. [lefthook](https://github.com/evilmartians/lefthook) is optional; without
it, setup writes plain `.githooks/`.

Install the plugin for the harness you lead from. A harness that only runs agents needs
only its binary on PATH.

```bash
# Claude Code
claude plugin marketplace add paulingalls/xp-plugin
claude plugin install xp-plugin@xp-plugin --scope user

# Codex
codex plugin marketplace add paulingalls/xp-plugin
codex plugin add xp-plugin@xp-plugin
```

In Codex, approve the plugin's hooks with `/hooks`; see [Codex notes](#codex-notes).

### Updating

```bash
# Claude Code
claude plugin marketplace update xp-plugin
claude plugin update xp-plugin@xp-plugin

# Codex
codex plugin marketplace upgrade xp-plugin
codex plugin add xp-plugin@xp-plugin
```

Restart to load the update. In Codex, approve the hooks again. Coming from 0.x, or from
local records before 1.7.0? See [docs/UPGRADING.md](docs/UPGRADING.md).

## Set up a repository

Run `/xp-setup`, or `xp.py setup` directly. The session banner prints the absolute path
to `xp.py`. Setup writes `.xp/config.yml`, `.xp/constraints.md`, `.xp/system.md`,
`.xp/milestones.md`, the git hooks and an empty plan, and refuses if `.xp/` already
exists. Then fill in:

- **Every `EDIT-ME` in the hooks.** pre-commit runs lint and quick tests in under a minute.
  pre-push runs the broader tests. The `sprint` hook is the release suite. `nightly` is
  optional and wired to your own scheduler. Test commands live only here.
- **`.xp/milestones.md`.** Goals in the user's words, each with a runnable Measure.
  `recover` lists milestones by title without running their Measures. For an existing
  `.xp/`, copy the plugin's `templates/milestones.md` there first.
- **`.xp/config.yml`.** Choose `versioning`, the `roles`, and whether to use GitHub
  issues; see [Configuration](#configuration).
- **`.xp/system.md`.** Describe the product, especially Surfaces & acceptance.
- **`.xp/constraints.md`.** The project's rules, which reviewers cite. Cap the entire
  UTF-8 file at 4,000 bytes to fit Codex's 10,000-byte SessionStart hook limit.

See [Where a project's agent instructions go](plugins/xp-plugin/INSTRUCTION-FILES.md)
when filling in these project files.

## Roles

Each seat in `roles:` is `harness/model[/effort]`, with harness `claude` or `codex`. A
card's `Executor:` line overrides `roles.executor` for that card. Each seat has its own
charter under [`agents/`](plugins/xp-plugin/agents).

| Seat | Does | Unset |
|---|---|---|
| `lead` | Drives the session: writes cards and slates, judges every finding, lands | required |
| `planner` | Plans one multi-file story before it runs | required |
| `executor` | Implements one story in its worktree, through the hooks | required |
| `reviewer` | Adversarial review of one story's diff | required |
| `plan-reviewer` | Reviews one card and its plan before execution | uses `reviewer` |
| `slate-reviewer` | Reviews the sprint slate before the sprint opens | uses `plan-reviewer` |
| `angle-reviewer` | Reviews the whole sprint under one angle | uses `reviewer` |
| `fixer` | Fixes the merged sprint-review findings | uses `executor` |
| `retro` | Post-release sprint retrospective | uses `reviewer` |
| `angle-triage` | Opt-in, security angle only: an exact `CLEAR` first line stands as the security review and skips its reviewer; any other answer launches the reviewer with the triage's sites | full review |

Pick a reviewer from a different model family than the executor. Three common layouts:

**Claude only** (the template's default):

```yaml
roles:
  lead: claude/opus
  planner: claude/sonnet
  executor: claude/sonnet
  reviewer: claude/opus
```

**Codex only**, with the lead in Codex (see [Codex notes](#codex-notes)). One family
cannot give cross-family review; a different model or higher effort for review is the
nearest substitute.

```yaml
roles:
  lead: codex/<model>/high
  planner: codex/<model>/high
  executor: codex/<model>/medium
  reviewer: codex/<other-model>/high
```

**Mixed**: this repository's own seats. Codex writes, Claude judges what Codex wrote, and
Codex reviews the plans Claude would otherwise share priors with.

```yaml
roles:
  lead: claude/claude-opus-5-5
  planner: codex/gpt-6.1-sol/high
  executor: codex/gpt-6.1-sol/medium
  reviewer: claude/claude-opus-5-5/medium
  plan-reviewer: claude/claude-opus-5-5/high
  slate-reviewer: codex/gpt-6.1-sol/high
  angle-reviewer: claude/claude-opus-5-5
  angle-triage: claude/claude-haiku-5-5
  fixer: codex/gpt-6.1-sol/medium
```

## Commands

```
xp.py setup                     scaffold .xp/ and the hooks
xp.py release stamp             publish merged change notes and push trunk plus tag
xp.py recover                   show dated digest, milestone titles, unfinished cards, open records
xp.py sprint plan <id>          fresh review of the slate
xp.py sprint open <id>          on branch sprint-<id> (e.g. sprint-auth-cleanup), cut from trunk by you
xp.py sprint review <id>        one reviewer per angle over the sprint, one fix pass
xp.py sprint land <id> [--tested-by REASON]  version check, merge trunk, push, sprint hook, PR
xp.py sprint post-merge <id> [--tested-by REASON]  release the fetched PR merge, then run the retro
xp.py story <id>                plan, plan review, execute, review; only missing stages
xp.py story review <id>         one more diff review
xp.py story land <id> [--tested-by REASON]   merge target, setup, push, Acceptance, close
xp.py free <slug>               mint the card; run again to walk it as a story cut from trunk
xp.py free land <slug> [--tested-by REASON]  merge trunk, setup, push, Acceptance, PR
xp.py free post-merge <slug> [--tested-by REASON]  release the fetched PR merge; close the patch
xp.py retro <id>                retry a released sprint's retro
xp.py card publish <id>         publish or update a shared card issue (opt-in)
xp.py card claim <N>            claim a card issue in this clone (opt-in)
xp.py bug | debt                file local records, or GitHub issues with github_issues: on
xp.py resolve --ref 224 --falsifier "..."    close an issue (opt-in) or local ID with a green falsifier
xp.py note "..."                append a local note
```

The three land commands accept `--tested-by "<reason>"` with nonblank evidence to
skip Acceptance (story/free) or the sprint hook (sprint). Land warns with the skipped
command and records `Not hook-verified at land: <reason>` in the story merge commit
or free/sprint PR body. Story/free still merge the target when its tip is missing
and push the attached branch; evidence skips only setup and Acceptance. Setup runs
on the integrated tree before push, then Acceptance runs on the published HEAD.
Without origin, land skips push. A branch already at origin's SHA is not pushed
again. Conflict refuses and restores the branch; setup or Acceptance failure keeps
the integrated branch for repair, already published if Acceptance failed. Story
close removes the local branch and worktree and keeps origin's branch. Free retains
both for the PR. Review disclosure is captured before integration and ignores clean
merges on retries, while retaining conflict-resolution work.
Free and sprint record the integrated, published tree. Sprint merges fetched trunk
and pushes before its hook; pre-push runs first and cannot rely on dependencies
installed only by the sprint hook. Post-merge reads the version from the selected
commit and tags that commit. If its tree differs, free post-merge reruns `worktree_setup`
and Acceptance detached at that SHA in the patch worktree. Setup or Acceptance failure
keeps the worktree and refuses tagging and close. Sprint post-merge reruns its hook at
that SHA only when the invoking checkout is on trunk and clean, then restores its branch.

Free and sprint post-merge also accept `--tested-by "<reason>"`: warn with the skipped
command and record `tested_by` in `landed.jsonl` or `release.json`. Free skips setup too.
With unchanged trees or this override, post-merge works from another branch, even dirty.
Sprint post-merge runs `sprint-close` in the invoking checkout; switch away from the
sprint branch before running it so it can delete that branch. After recording the release,
it deletes origin's contained slate branches in one deletion-only push with leases.
Unmerged or concurrently advanced branches stay; a refused cleanup warns and the
release completes.

Sprint ids are slugs used verbatim in the slate, branch and data directory. Numeric ids
are valid too: `078` and `78` name different sprints. Review reads the merge base with
fetched `origin/<trunk>`, or local trunk when origin is absent. Dry-run review fetches too.

Every subcommand answers `--help`, and every refusal names the next action.

## The card

Cards live in the plan file that `recover` names.

```
#### story-001 — <title>   [planned]
Context: <one paragraph: what this story changes, for whom, and why now>
AC:
- Given a cart with no items, When the shopper adds one item, Then the cart shows 1 item
Files: src/cart.py, features/cart.feature
Acceptance: <your runner> features/cart.feature
Executor: codex/<model>/medium
```

The Executor line is optional and overrides `roles.executor`.

Status is `planned`, `in-progress`, `done` or `retired`; free cards use the id `free-<slug>`.
Acceptance is one shell line, run from the repo root, that executes the ACs; Gherkin is
recommended. Falsifiers are shell lines too, run once when a record is filed or resolved.


## Configuration

| Key | Meaning |
|---|---|
| `trunk` | Release branch, only when it is not the default branch |
| `github_issues` | Optional `on` or `off`; unset means off. Enables card publishing/claiming and GitHub bug/debt filing and numeric resolution |
| `versioning` | Required: `off`: the project owns versions and tags; `on`: every sprint and free patch is tagged; `notes`: branches carry change notes, stamped after merge |
| `version_files` | With versioning on or notes: comma-separated JSON manifests whose version the tag must match, or `none` for no manifest |
| `worktree_setup` | Optional shell line before agents, at story/free land after target integration and before push, and before changed-tree free post-merge Acceptance. Must be safe to re-run in an existing worktree. Nonzero refuses: a failed spawn removes only the worktree and branch it created; post-merge keeps the worktree |
| `worktree_teardown` | Optional shell line after `free land` hands off the PR, and before `story land` or `free post-merge` removes the worktree. Must be safe to run twice. Nonzero warns and cleanup continues. Free land retains the worktree and branch |
| `lifecycle_command` | Optional shell line with two appended, shell-quoted arguments: event and id. `sprint-open <id>` runs in the invoking repo root before recording the open sprint; `story-close <card-id>` in the story worktree after green Acceptance and before merge; `sprint-close <id>` in the invoking repo root during post-merge before the tag/release record. Nonzero refuses the guarded step. Free patches emit no lifecycle events |
| `debt_budget` | Maximum share of a sprint spent on debt |
| `codex_sandbox` | Sandbox for Codex agents: `danger-full-access` (default) or `workspace-write` |
| `roles` | The seats; see [Roles](#roles) |

Project commands run with `sh -c`; unset or empty keys disable them. Configuration comes
from the invoking checkout. Output streams live and logs stay under `<data>/logs/`.
Projects bound their own scripts and make them tolerate retries: failed lifecycle steps
and teardown cleanup may rerun. A sprint-close retry after its release tag skips the event.
Dry-runs and free-card minting run no project commands. Post-merge dry-runs fetch too.

## Change notes

Choose `versioning: notes` to keep release versions out of parallel branches.
Before free or sprint land, add `changes/<actual-git-branch>.md` (nested for `/`):

```markdown
Bump: patch
Describe the change in user terms.

Release steps: none.
```

Exactly one `Bump: major|minor|patch` line and a `Release steps:` line are required.
Release steps may hold a list; they remain generic text. Leave CHANGELOG.md and
configured manifest versions to the stamp. Land validates the note before proof;
post-merge closes without tagging and prints the next command.

On clean trunk equal to origin after fetch, run `xp.py release stamp`. It bumps the
highest exact origin `vX.Y.Z` tag by the highest Bump among pending notes, writes
configured manifests (`version_files: none` writes none), inserts one CHANGELOG
section in note adding order, and deletes consumed notes. It commits `release: X.Y.Z`,
creates an annotated tag and pushes directly to trunk, atomically with the tag.
A protected trunk needs a bypass for that push. Publication is CHANGELOG only.

## Where state lives

The repository holds `.xp/` and the hooks. State lives in a per-clone data root,
`~/.xp/data/<id>/` or `$XP_DATA`: local working copies of plans, append-only bug/debt
records and notes in `work.md`, session digest, story plans, reviews and handbacks,
release records, agent logs and worktrees. Linked worktrees share their clone's data.

With `github_issues: on`, bug/debt records are issues in the checkout's GitHub
repository. Publish a card with `xp.py card publish <id>`, then run
`xp.py card claim <N>` in the other clone. Planned non-slate cards without an Issue
move verbatim onto the issue, followed by `Published by:`; stdout counts moved lines.
Claim imports every line plus Issue. Claimed updates stay verbatim except Context
stays the issue's. Retained originals send heading, Measure, AC, Files, Acceptance,
Evidence and Executor with `Context: local to <owner>`; the rest stays local.
Before publishing, the lead inspects every line down to the next `#`–`####` heading
for personal material; gitleaks catches secrets only. Claims use
`clone:<directory>@<machine hash>` labels. Recover shows holders and merged cards
awaiting evidence.

After recording the release and cleaning up, free post-merge updates its card's
`Issue: #N`; sprint post-merge updates only done cards in its slate. Without
`Evidence:`, it closes the issue with a comment naming the merge SHA. With
`Evidence: <command>`, it adds the `merged` label and comments the SHA, leaving
it open. Recover reads that label to show “merged, awaiting evidence”. Close it
with `xp.py resolve --ref <N> --falsifier "<Evidence>"` after the evidence is green.
A judged read's committed record can be evidence:
`git cat-file -e origin/<trunk>:docs/research/<record>.md`.
If an issue update fails, the release is already recorded: run the exact remaining
gh commands printed by the refusal. Post-merge cannot rerun after release.

## Codex notes

- **Trust the hooks first.** Codex reports `hook: SessionStart Failed` for unapproved plugin hooks,
  and the lead receives none of the plugin's text. Approve them with `/hooks`, and again
  after every plugin update.
- **A Codex lead needs `codex --sandbox danger-full-access`.** Under the default
  `workspace-write`, a nested `codex exec` cannot initialise inside another Codex session.
  The network a nested `claude -p` needs is also off. A Claude lead has no such limit.
- **Spawned Codex agents run with `danger-full-access` by default.** Setting
  `codex_sandbox: workspace-write` confines them, and also blocks nested `codex exec`,
  Docker and loopback networking inside them.

## License

[MIT](LICENSE)
