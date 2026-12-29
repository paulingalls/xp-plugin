# Changelog

Release notes started at v0.6.0; earlier entries are summarized from their
tag and merge messages. Full detail lives in the merge history and the
per-sprint review reports.

## v1.29.0

- Every role is told one place for temporary files: `<data>/scratch/<id>/`, where `<id>` is its
  card, or its sprint when it has no card, and never a path under `/tmp`. Roles had been leaving
  folders in `/tmp` that nothing removed. The rule is in `SCRATCH.md` in the installed plugin.
- The folder is shared by a card's roles, so a reviewer can read what the executor left there. It
  is kept when a story lands on the sprint branch.
- Sprint post-merge, a rerun of `xp.py retro <id>` and free post-merge delete it. Anything that
  must outlive the release belongs in the handback or findings text.

Release steps:
- Folders that earlier cards left in `/tmp` or under `stories/<id>/` in the data directory are not
  removed. Delete them by hand when no card is running.
- In Codex, approve the plugin's hook again with `/hooks`.

## v1.28.6

- Codex roles get their effort through `--effort`. The old `-c model_reasoning_effort` form is
  deprecated and put a warning at the top of every Codex role log.
- A story's start copy of its card is now `card-at-start.md`, not `card.md`. It is kept to show
  how the card changed since; editing it never reached an agent. Edit the card in the plan file.
- The README says what an unapproved Codex hook looks like: `hook: SessionStart Failed`, and the
  lead gets none of the plugin's text until `/hooks` approves it.

Release steps:
- Codex roles need a Codex CLI that has `codex exec --effort` (checked with 0.180.0). An older one
  refuses the option.
- For a story in progress, rename `stories/<id>/card.md` in the data directory to
  `card-at-start.md`. Otherwise the next run takes a new copy, and the reviewer no longer sees
  card changes made before it.
- In Codex, approve the plugin's hook again with `/hooks`.

## v1.28.5

- New guide, `INSTRUCTION-FILES.md` in the installed plugin: which agent receives `CLAUDE.md`,
  `AGENTS.md`, `.xp/constraints.md`, `.xp/system.md` and private memory in Claude Code and Codex,
  where a new rule goes, and what to take out of a file that has grown too big. The README and
  `/xp-setup` point to it.
- A retro prefers a hook, lint rule or test to new rule text, then changing or deleting an
  existing line. New text names what it replaces, and a written rule that was broken again is
  enforced, replaced or deleted, never lengthened.

Release steps: none.

## v1.28.4

- `recover` prints the dated session digest first, then milestone titles. It no longer prints
  each milestone's Measure command, which could fill the part of a long output that a harness
  shows and hide the digest. `xp.py free <slug>` still runs the Measures.
- A lead is told to read `.xp/system.md` before writing cards, by `xp.py free` and by
  `/create-sprint`. Spawned agents receive that file; the lead does not.
- The session-start text is as short as in v1.28.2 again. v1.28.3 made it 34 bytes longer, which
  cut the end of a `constraints.md` that was over the 4,000-byte cap. Skip v1.28.3.

Release steps: none.

## v1.28.3

- `recover` prints a line above the session digest: when it was last written, the time now, and
  the gap between them. Before, a session on another machine could take an old digest as current
  (#325). The time is the file's own, so nobody stamps it, and any edit to the file resets it.
- The close instruction says to leave out of `session.md` what the repo or GitHub already
  records, such as versions, caps and open PRs.

Release steps: none.

## v1.28.2

- A reviewer, fixer or executor that breaks code on purpose now stops a run that hangs. It
  limits each run to about three times the unbroken time, at least 30 seconds, through its
  own shell tool. Before, a hung test could hold a sprint review until someone noticed.
- A hang is reported as a finding, never as a caught defect: a busy machine can look the
  same. The ban on `timeout` stays, because it leaves test workers running.

Release steps: none.

## v1.28.1

- No change to the installed plugin. This repository's own tests and git hooks now run
  through [proof](https://github.com/paulingalls/proof), which reuses passing results and
  shares runs between machines.

Release steps: none. Contributors run `bun install --frozen-lockfile` before committing.

## v1.28.0

- Land tests a commit every machine can fetch. Story, free and sprint land merge a
  moved target into the branch as a real commit, push it, then run Acceptance or the
  `sprint` hook on that pushed commit. Before, they tested a detached trial merge that
  was never pushed. A test runner that shares work between machines can now share these
  runs; the project's own commands must ask it to.
- Order at land: merge, `worktree_setup` (story and free), push, proof, then the local
  merge or the PR. A conflict refuses and restores the branch. A refusing pre-push hook
  stops land before the proof. When origin already holds the commit, nothing is pushed
  and the hook does not run again.
- After a red proof the branch keeps the merge and stays pushed. Fix, commit and land
  again. The merge alone is never listed as `unreviewed`, and the line now ends in
  `^<base>`, so running `git log` on it leaves out the commits the merge brought in.
- Executors and fixers push their branch before each Acceptance run, and never rewrite a
  commit origin already holds.
- Story branches now appear on origin. Sprint post-merge deletes the sprint's merged
  ones in one push that skips the pre-push hook, since it publishes nothing.
- `xp.py story review` on a landed free patch no longer includes trunk commits the local
  trunk lacks.
- With no remote named origin, nothing is pushed and land works on local branches.
- Codex roles under `codex_sandbox: workspace-write` can commit in a story worktree again:
  Codex write-protects a worktree's own git directory unless it is granted by name.

Release steps:

- If your `sprint` hook installs dependencies, install them in the pre-push hook too:
  sprint land now pushes first, so pre-push runs before the `sprint` hook.
- Pre-push now runs on story branches and before agents' Acceptance runs. If it holds
  slow tests, consider moving them to the `sprint` hook or a merge step.
- If CI runs on pushes to every branch, it now runs on story branches; limit it to the
  branches you mean.
- If a `sprint` hook comment says it runs mid-merge or on a trial-merged tree, correct
  it: it runs on the clean, pushed branch with trunk merged in.

## v1.27.1

- Executors and fixers remove worktrees they create before handback. Land warns
  about external worktrees made since a story started, asking the lead to check
  for running roles before removing them.

Release steps: none.

## v1.27.0

- A card a design review proposes for older code is decided at sprint close: the
  fixer hands it back in the review's words, and the lead mints it with
  `xp.py free <slug>` or drops it with a reason recorded by `xp.py note`, then tells
  the user both lists before land.
- The retro no longer records a proposed card as a sighting, so a second proposal on
  the same code no longer proposes a refactor milestone. Seam and cap questions
  still do.

Release steps: none.

## v1.26.3

- Plans replace an existing-sites or covering-tests list past twenty entries with
  its search, count and the three rows that best show the pattern.

Release steps: none.

## v1.26.2

- Plan review reads the plan, its own corrections included, as the code it will
  produce: a copied rule, a rule handed to each caller, or a flag on shared code for
  one caller gets one owner, or the plan records why two must stay.

Release steps: none.

## v1.26.1

- No behaviour change. The retro now takes each hook log's name, the config key that gates
  it and the run-record format from the module that writes them, so a change to a hook
  writer can no longer leave the retro reading a log as absent or a run as unrecorded.

Release steps: none.

## v1.26.0

- Sprint review now has one reviewer read the commits its fixer made, written to
  `review-<n>.fixes.md`, when they change 150 or more lines outside tests and Markdown.
  A smaller fix pass gets no fixes review: the lead reads those commits, and the release
  PR names them. Each sprint review file records the commit it read, and the release PR
  names any range committed after the last review as `unreviewed:`. Nothing refuses.
- The retro's hook summary shows one record per hook run. Lines a project's own
  scripts print starting with `$ ` no longer split a run into records with a missing
  head or exit, and logs a project never writes (no `lifecycle_command`,
  `worktree_setup` or `worktree_teardown`) are no longer listed as absent.
- A retro answer with a sentence before its JSON is kept, and a third proposal no
  longer discards the retro. "At most two" remains advice to the retro.
- A lead answers a `QUESTION:` by rewriting the line as
  `ANSWERED QUESTION: <question> -> <ruling>`. The question and its ruling stay in the
  file for the retro. Deleting the line still works.
- Plans list the tests already exercising a behaviour, extend one where it covers the
  change, and say why a new rule lives in its named owner. The plan reviewer cuts a
  planned test an existing test already covers.
- A finding dropped as loud cites the run that showed the failure loud.
- The constraints template's file-size cap covers code files; Markdown is exempt.

Release steps: none. Projects that noted lessons about lost hook heads or exits in
their retros can close them citing this release.

## v1.25.3

- Claude roles close shell stdin so a reader after a heredoc sees EOF instead of
  hanging. Heredocs and pipes still work.
- A role's Bash default timeout is now one hour; the maximum remains four hours.
  Limits already set in the lead's environment still win. A role command needing
  more than an hour must pass its own `timeout` on the Bash call.
- A Claude role's `CLAUDE_ENV_FILE` now names the plugin's shell env file,
  replacing any value set in the lead's environment. Codex roles are unchanged.

Release steps: none.

## v1.25.2

- Slate review asks who owns overlapping user outcomes even when rules, inputs or
  eligibility differ, leaving older duplication untouched by the slate alone.
- Each slate review question asks one decision and states the work each answer
  changes.

Release steps: none.

## v1.25.1

- Push secret scans now read commits when the remote path or URL contains a space,
  refusing outgoing secrets on existing and new branches. Clean pushes to existing
  branches still exclude their published history.

Release steps: setup does not overwrite existing hooks. Re-copy the installed
plugin's `templates/hook-lib.sh` over an uncustomized `.githooks/hook-lib.sh`.
For a customized library, replace its one `push_remote=` line with:

```sh
  push_remote="$(printf '%s' "$1" | tr ' ' '?')"
```

## v1.25.0

- The pre-push secret scan reads only commits the remote lacks, so merging a trunk
  whose published history holds a gitleaks finding no longer refuses the push. A push
  hook that does not pass git's remote name now refuses for existing branches too.
- Slate reviewers search the whole product, by the user-visible problem, for a solution
  that already exists, record where they looked, and raise a `QUESTION:` for a second one.
- Planners list `## Existing sites` in every plan; plan reviewers rerun that search.
- Executors name in the handback each Acceptance or hook red that went green without a
  change that fixed it; story reviewers judge each one.

Release steps: `xp.py setup` does not overwrite `.githooks/hook-lib.sh`. Diff yours against
the plugin's `templates/hook-lib.sh`. If you never customized it, copy the template over it.
If you did, set the existing-branch range in `secrets_scan_push` to
`scan_range="$local_sha --not $remote_sha --remotes=$push_remote"` and move the empty
`$push_remote` refusal above the `case "$remote_sha"`.

## v1.24.0

- Executors and fixers wait for hooks and Acceptance legs to exit and read the
  result before editing tracked files; commits whose hooks overlapped file changes
  are redone.
- Retros count defects named by any review before release as caught and route
  actions for tools the repository does not own to Upstream.
- Lessons dropped by the lead stay dropped when sighted or proposed again.
- Plan reviewers put Acceptance changes in the card; advisory prose is checked
  by prompt delivery, size and the story reviewer's reading against each AC clause.
- Claiming a retained card body whose full text another clone holds refuses and
  names its owner.
- With `versioning: notes`, a free executor's prompt names the exact
  `changes/<branch>.md` path free land checks, so no rename is needed.

Release steps: none.

## v1.23.0

- JUDGMENT names Beck's *Tidy First?* as the shared design standard; the design
  angle and slate reviewer cite it.

Release steps: none.

## v1.22.0

- Hook logs record each invocation's HEAD. Retros receive failed output tails and
  intervening project commits to distinguish hook catches from retries.

Release steps: none.

## v1.21.0

- The test-vacuity angle owns mutation and AC-clause checks for sprint review;
  free-card story reviews receive the same angle. Sprint story reviewers no
  longer inventory and mutate tests, guards and AC inputs.
- The fixer settles vacuity findings itself: delete a redundant test, delete an
  unnecessary guard, or repair the killing test, in that order, with observed
  red evidence for retained coverage. Only AC, scope or settled-design choices
  go to the lead.

Release steps: none.

## v1.20.0

- Retros count a defect as a miss only when a review covering it passed it
  unnamed, or no review covers it. A defect named by its next covering review is caught, including
  findings the lead lands unfixed and a later review or fixer fixes.

Release steps: none.

## v1.19.3

- Answered rulings such as "- QUESTION answered: keep the Measure" no longer
  block sprint open or the story walk; explicit question markers still block,
  including standalone markers without a colon (#299).

Release steps: none.

## v1.19.2

- Sprint review runs the test-vacuity angle alone, after the other angles, so no
  reviewer reads code it is mutating. Review refuses before the fixer when an
  angle reviewer leaves the checkout dirty (#295).

Release steps: none.

## v1.19.1

- Story reviewers and the test-vacuity angle run each mutation's check once, one
  at a time, in the foreground, with the narrowest command that reaches the test,
  never under `timeout`, `&`, xargs/parallel or a backgrounded loop, and record a
  hang as a finding. A reviewer's loop of `timeout` test runs had orphaned test
  workers until the machine panicked.
- A falsifier (`xp.py bug|debt|resolve`) or Measure that runs past its timeout
  is killed with its whole process group, so a test runner's workers no longer
  outlive it. A descendant that starts its own session still escapes.

Release steps: none.

## v1.19.0

- Story reviewers write a row per AC clause naming its credited test, the setup
  step or assertion input made a no-op, and the result; still green is a finding
  (#286).
- Post-review fix advice asks the lead to name the finding and the mutation
  observed red in the commit body. Another story review remains optional (#264).

Release steps: none.

## v1.18.2

- Slate and plan reviewers raise QUESTION for a new or changed Measure term that
  is already green at the merge-base or stays green when what it observes is
  deleted (#287). Plan reviewers also apply this case to sprint stories that
  change the Measure.

Release steps: none.

## v1.18.1

- Planners no longer restate the card's AC or Acceptance in the plan, so a card
  edited while the planner runs leaves no stale copy for plan review to compare
  (#283). Land still runs the card's Acceptance, and the executor reads the live card.

## v1.18.0

- The constraints template replaces the test-line ratio with each kept test
  catching a defect no other test catches. Test reviews check for duplicate
  catches and test edits made to save lines.
- Sprint design reviews trace the next-change cost of copied rules, specific
  dependencies in general code, added jobs, coupled splits and structural tests.
  Story reviewers ask whether a routine or shared type gained another job or
  copied another module's rule.
- Planners name where behavior lives and what it must not import, choosing the
  smallest change that leaves each rule with one owner. Plan reviewers ask which
  function, registry or shared type the plan widens.
- Executors meet a line cap by moving out a responsibility that changes for its
  own reason, or hand back a QUESTION when extraction cannot meet it.
- Red, green, refactor: plans name the preparatory refactor that makes the change
  easy (or why none is needed) and what the refactor after green leaves better;
  executors name each refactor commit with its green runs before and after.
- Design reviews fix older shape in touched code when a behavior-preserving
  change in those files clears it, and route larger work as
  `drop (older shape: <card>)`.
- Retros treat older-shape drops and out-of-card seam or cap questions as
  sightings of the code they name; a second distinct sprint on the same code
  proposes a refactor milestone with a windowed, sibling-glob Measure.
- The template's test rule drops the 2x line ratio: each kept test catches a
  defect no other test catches, and tests are never compressed or stripped to
  save lines. Test-vacuity reviews flag a duplicate catch or a compression.

Release steps: existing consumers update `.xp/constraints.md` items 2 and 4 by
hand from `plugins/xp-plugin/templates/constraints.md`. Item 2 replaces the
test-line ratio with unique defect catches. Item 4 keeps the small-file caps and
meets them by moving out a second responsibility, never by cutting at a line count.

## v1.17.2

- A retro seat may cite an open lesson by its issue number (#N); it counts as a sighting
  of the ledger line carrying that issue instead of failing the retro (#277).

Release steps: none.

## v1.17.1

- Story reviewers derive the guard inventory from the non-test range diff and
  record each operand's mutation and failing check, or why it needs none.

Release steps: none.

## v1.17.0

- Card sync and post-merge write only issues labelled `card`. Linked bug, debt,
  lesson and unlabelled issues keep their text, labels and open state, including
  when a card is retired. Skips name the issue and the next action.
- Reuse existing clone and merged labels without changing their color or description.

Release steps: post-merge no longer closes linked bugs. Close a fixed one with
`xp.py resolve --ref <N> --falsifier ...`, using a green falsifier on the landed tree.

## v1.16.1

- Delete redundant Python plumbing and restating docstrings without changing behavior:
  shipped Python is 3,903 lines, restoring 97 lines of headroom.

Release steps: none.

## v1.16.0

- With GitHub issues enabled, the lessons ledger is `Lessons.md` in the project's
  wiki, shared by every clone on every machine, instead of one file per machine.
  The retro clones the wiki, pushes after each step, and refuses loudly when
  another retro pushed first. Lesson ids no longer collide across machines, and
  a line whose lesson issue closes is removed (the closed issue is the record).
- The retro may cite a closed lesson issue as `#N`; a fix sighted again becomes
  "Replacement for #N". Filed lesson issues no longer carry the local `L<n>:` id.
- The retro's JSON contract lives only in its charter.

Release steps (each project with `github_issues: on`, once):
1. Create the wiki's first page in the browser, if the project has no wiki yet.
2. Merge every machine's `~/.xp/projects/<owner>/<repo>/lessons.md` into one
   `Lessons.md` in the wiki: drop lines whose lesson issue is closed, keep one copy
   of each line with an open issue, merge duplicate sightings, renumber.
3. Remove each machine's local `lessons.md`. Until then the retro refuses.

## v1.15.2

- The executor meets a line cap or gate by extracting, never by deleting a guard,
  test or why-comment; when extraction cannot meet it, it hands back a question.
  Three consumer sprints lost why-comments to a line cap and paid a review round
  to restore them.

Release steps: none.

## v1.15.1

- Moving card publication preserves every line, including unlisted fields and
  prose, and reports the moved line count. Removed the Context-writing agent.
- Claimed updates preserve every non-Context line and the issue's full Context;
  private local Context edits stay local. Retained originals keep their
  allowlisted body and local Context placeholder.

Release steps: none.

## v1.15.0

- With GitHub issues enabled, `card publish` moves a planned card outside any
  sprint slate onto its issue instead of leaving a second copy in plan.md that
  went stale once another clone landed it. A new `publisher` seat (falls back
  to the reviewer role) writes the issue's public Context, scanned by gitleaks;
  `card claim N` brings the card back in any clone, Context included. Slate
  cards stay local and keep their private Context. A failed publish leaves
  plan.md unchanged, and a card edited while publishing is kept.
- `recover` marks local-only cards with `xp.py card publish <id>`, and the
  free-card mint `next:` line offers publishing beside running it here.
- Issue filing, publication checks and repository lookup are each done in one
  place (about 55 fewer shipped lines).

Release steps: none.

## v1.14.1

- `story land` no longer runs the milestone Measures after every sprint story.
  Readings are taken where progress is judged: free mint, free close and sprint
  close.

Release steps: none.

## v1.14.0

- Retros close open lesson issues whose fixes have landed, citing a closed issue,
  repository commit or project rule in the completion comment. Linked ledger rows
  become applied in the same retro. Dropping lessons remains the human's ruling.

Release steps: none.

## v1.13.0

- With GitHub issues enabled, retros automatically publish proposed lessons,
  including existing unfiled proposals. Reruns retry pending filings and retain
  saved issue receipts; a failed receipt write names the manual repair.
- Removed manual lesson filing and unfiled proposal recovery rows.
- Retros receive live open and recently closed bug, debt and lesson issues,
  alongside project rules, to avoid proposing work already covered.

Release steps: none.

## v1.12.2

- The story reviewer treats handback reds as claims to re-run independently,
  dropping each guard operand on its own and isolating each site when an input
  is shared by two sites.
- Planning no longer proposes card Files corrections or checks Files against
  the plan.

Release steps: none.

## v1.12.1

- `free post-merge` no longer needs the card's worktree or local branch. Land
  records the PR tip it pushed; when `gh pr merge --delete-branch` removed both,
  post-merge finds the merge from that tip, reruns Acceptance in a fresh detached
  worktree when the merged tree changed, and closes. Its refusals no longer point
  a landed card at `xp.py free <id>` or `xp.py story <id>` (#245).

Release steps: none. A free card landed before 1.12.1 has no recorded tip: keep
its local branch until post-merge runs, or write the PR head SHA to `tip` in its
story directory.

## v1.12.0

- `sprint open` refuses unanswered questions in the slate review and prints the
  steps to ask the human, record the ruling, remove the question and retry.

Release steps: none.

## v1.11.0

- Story and free commands print closing steps where they apply: finding dispositions,
  reviewer commits for lead judgment, card proposals, session rewrites, fixes after
  PR land, and trunk updates with milestone reporting after free close.
- Remove the story and free closing skills; follow the commands' printed steps.

Release steps: none.

## v1.10.0

- After a story lands, fetch trunk and, only when the sprint lacks trunk commits,
  show their count, up to five subjects, files both sides changed since the fork,
  and the merge command to run on the sprint branch. A failed fetch warns that
  drift went unchecked and never blocks the land. Without origin, compare local trunk.

Release steps: none.

## v1.9.0

- `sprint post-merge` ends with a fresh-context retro seat (`roles: retro`, falling back to
  the reviewer) over the sprint's slate, reviews, handbacks and hook exits. It writes
  `retro.md` in the sprint's data directory, records each miss as a sighting in the
  project's lessons ledger shared by its clones, and prints at most two proposals with
  their why. It applies nothing and never fails the release; `xp.py retro <id>` reruns it.
  The lead no longer writes the retro from a template.
- With `github_issues: on`, `xp.py lesson file <n>` files a proposed lesson as an issue.
  `recover` lists open proposals until their issue closes; a closed lesson sighted again
  is proposed for deletion or replacement.

Release steps: none.

## v1.8.0

- `story`, `free` and `sprint plan` refuse a card whose Files line is empty, bulleted or
  ends in a comma, before any agent starts. A fresh free card still mints blank.
- `sprint review` lists the fixer's commits and refuses to continue when the fixer leaves
  uncommitted changes. The sprint-close skill tells the lead to read each fixer commit.
- The fixer never removes an assertion, guard or test to fit a cap or turn a run green;
  it hands such a finding to the lead, and runs green the Acceptance of every card whose
  Files it touched.
- The executor's handback says how each added or changed test was seen red; where card,
  plan and plan review disagree, the card wins. The reviewer starts with a new test or
  guard the handback shows no red for.
- The slate reviewer greps the tests and gates that read what a card changes, and checks
  that no trunk commit, open PR or claimed card already does the work.
- A card's Files line is documented as an estimate, never compared with the diff at land;
  a diff outside it is not a review finding by itself.
- PROCESS: a long leg is backgrounded by the harness, with no timeout and no `&`, its
  output written to a file and read back.

Release steps: none.

## v1.7.2

- `card publish` and lifecycle sync keep AC bullets that contain a colon (e.g. a quoted
  `error::DeprecationWarning`). Before, such a bullet and every AC line after it were
  silently dropped from the issue body.

Release steps: none.

## v1.7.1

- Landing again after a review fix updates the branch's open PR (title, body) and
  exits 0, instead of failing at `gh pr create` with "open the PR by hand" (#233).
  Applies to free and sprint land.

Release steps: none.

## v1.7.0

- Add opt-in `card publish` and `card claim`: scanned, allowlisted card issues and
  ownership shared across clones; Context stays local.
- sprint open and story/free land republish a card's title and text to its issue, so
  review edits reach other clones. Only the holder's copy is published: publish and
  republish refuse a card another clone holds. Story start republishes, so recover
  shows each shared card's status; a claim refusal prints the holder's release command.
- `github_issues` defaults to off. Bug/debt records file locally without gh or
  gitleaks; recover and local resolution work offline. On preserves issue filing.
- After release, free post-merge closes its card issue; sprint post-merge closes
  done slate cards' issues and closes retired ones as not planned unless another
  clone holds them. sprint open, story start and land take an unclaimed card's
  holder label, so no clone claims a card mid-run. An Evidence command leaves the issue open with a
  `merged` label and merge-SHA comment for green
  `resolve --ref <N> --falsifier "<Evidence>"`. Failed updates print the remaining
  gh commands for manual recovery; released post-merges cannot rerun. Recover
  shows holders and merged cards awaiting evidence. Clone identities include a
  hashed machine name.

Release steps: projects that file records as issues set `github_issues: on` in
`.xp/config.yml`.

## v1.6.2

- Land and post-merge read the release policy from the lead's on-disk
  `.xp/config.yml` when `.xp/` is kept out of git; a config committed at the
  target ref still wins, and a tracked config missing there still refuses (#228).
- Lower the documented constraints.md cap to 4,000 bytes: at 4,500 a long
  plugin or data path pushed the SessionStart banner past its budget (#229).

## v1.6.1

- Fix loud failures certain or likely on the ordinary production path; require
  rare failures and too-big fixes for loudness-based drops, and reject deferred
  production verification as a drop reason.

## v1.6.0

- Bug and debt records become shared GitHub issues; filing requires authenticated gh.
- Scan outbound record text with gitleaks before any gh call; refuse without scanning.
- Numeric resolve closes an issue with green falsifier output. Nonnumeric legacy IDs
  and notes remain local; recover shows issues and legacy records, tolerating gh failure.
- Release step: open an issue for each local open record, then resolve its old local ID
  with a green falsifier pointing at that issue (see README migration commands).

## v1.5.2

- Free post-merge and story land finish closing when invoked inside the worktree being removed.

## v1.5.1

- Free and sprint land reject malformed added or modified change notes before opening a PR.

## v1.5.0

- Add an optional security angle triage seat: exact CLEAR records its reasons and skips the full reviewer.
- Escalation preserves the triage answer as starting sites for the security reviewer, with the full range map retained. Other angles always run.

## v1.4.5

- Agent charters stop requesting sources already bundled in their prompts; each prompt opens with an instruction to use those copies.
- Plan and slate reviewers locate cards by search and read only their line ranges for targeted edits.
- Executors and fixers read code by search and line range, reserving whole-file reads for editing most of a file.

## v1.4.4

- Story and free land rerun worktree_setup at the trial merge before Acceptance; setup failure refuses land.

## v1.4.3

- Free and sprint land use the merge target’s committed release mode to validate change notes.
- Free and sprint post-merge use the merge commit’s release mode and refuse malformed pending notes before closing.

## v1.4.2

- Failed captured git commands report complete stdout and stderr, including hook reasons.

## v1.4.1

- Stop story and free walks before review when handback.md contains a QUESTION;
  name how to resume unfinished work or review the committed part as it stands.
- After review, name the lead's default: fix findings with commits in the worktree,
  then land; re-run the executor only for a finding needing a fresh implementation.

## v1.4.0

- Add `versioning: notes`: branches carry required Bump and Release steps notes;
  free and sprint post-merge close without claiming a version.
- `xp.py release stamp` publishes merged notes to CHANGELOG, updates manifests,
  and atomically pushes the release commit on trunk and its annotated tag.

## v1.3.2

- Sprint land and free/story land run proof on a clean, detached commit of the
  trial merge so content-keyed runners can record greens. The original branch
  and tree are restored after proof, including when proof fails.

## v1.3.1

- Setup's next step names `.xp/milestones.md`, and free mint says to copy
  `templates/milestones.md` when the file is missing.

## v1.3.0

- Successful story land and free mint run each milestone's Measure and print
  distances, elapsed seconds, and the measured checkout's branch, short SHA and
  dirty state. Recover shows each Measure first but never runs it: it runs at
  every session start in any clone, so a repo's own shell must not run unasked. Failed or timed-out Measures print
  their output and status, then continue; each command has a 60-second wait.
- Existing consumers: copy `templates/milestones.md` into `.xp/milestones.md`,
  replace the placeholder with your goals and Measures, and move goals out of
  plan.md milestone blocks. Setup refuses an existing `.xp/`.
- After free or sprint post-merge, check out trunk, update it to the released
  merge, run each milestone's Measure from the repo root, and report it to the user.

## v1.2.1

- CLI stdout is line-buffered so newline-terminated output keeps execution order
  in redirected logs, including Acceptance output before pre-push output.

## v1.2.0

- Free land releases worktree test resources after PR handoff while retaining its
  worktree and branch. Setup must be safe to re-run; teardown safe to run twice.
  Rerun setup before testing review fixes after land. Changed-tree free post-merge
  reruns setup and Acceptance at the merge SHA in the patch worktree; failure keeps it.
- Free and sprint post-merge fetch trunk and release the PR merge commit with its
  committed manifest version, even from a dirty lead checkout on another branch.
  Squash/rebase merges use the fetched tip, which can include later work. Tags stay local.
- Both post-merges accept nonblank `--tested-by "<reason>"`, warn with the skipped
  proof command, and record `tested_by` in landed.jsonl or release.json. Without
  evidence, changed-tree sprint proof still needs clean trunk and runs at the merge SHA.
  Sprint-close runs in the invoking checkout; leave the sprint branch before close.

## v1.1.2

- Story, free and sprint land accept `--tested-by "<reason>"` to skip the land-time
  Acceptance or sprint hook on stated evidence. Land warns with the skipped command
  and records the reason in the merge commit or PR body. Trial merges and all other
  checks remain; free and sprint post-merge rerun proof when trunk's tree differs.

## v1.1.1

- Executors read their supplied card and propose card changes in the handback for
  the lead to apply or reject before land; they no longer edit the slate.
- Sprint planning checks each selected card's Acceptance shell syntax before the
  slate review. Story and free starts check it before any stage, including dry runs.
  These checks parse without executing; missing Acceptance remains land's refusal.

## v1.1.0

- Sprint ids are slugs used verbatim in slate headings, branches and data directories,
  such as `auth-cleanup`. Numeric ids remain valid; `078` and `78` are distinct ids.
- Sprint review uses the merge base with fetched `origin/<trunk>` so stale local trunk
  and later peer work do not contaminate the review range. Dry-run fetches too. Without
  origin, review uses the merge base with local trunk.
- Before upgrading, land every open sprint using your installed version. Then upgrade
  to 1.1.0; existing sprint ids and branches are not migrated.

## v1.0.6

- An edit to a story's `plan.md` after its review (an executor's deviation notes, a lead's
  QUESTION answer) no longer schedules a second plan review or fails `xp.py story` after a
  green execution. Re-planning works as before: the planner deletes the old review.
- The reviewer no longer runs the card's whole Acceptance. `story land` and `free land`
  already run it on the merged tree; the reviewer runs what confirms a finding.
- `sprint land` trial-merges `origin/<trunk>`, fetched at the start of land, instead of
  the clone's local trunk, so a release a sibling clone already pushed is in the tested
  tree, or refused as a conflict before the sprint hook runs.

## v1.0.5

`free land` and `sprint land` run `git push` uncaptured, so a refusing pre-push hook's own
output (the red job and its error) reaches the lead instead of only "failed to push some refs".

## v1.0.4

`free post-merge` reruns the card's Acceptance only when trunk's tree differs from the
tree `free land` tested, as `sprint post-merge` already did with the sprint hook. A
patch landed before 1.0.4 has no recorded tree and still reruns.

## v1.0.3

Restore optional project commands in `.xp/config.yml`: `worktree_setup` before agents,
`worktree_teardown` before cleanup, and `lifecycle_command` at sprint open, story close
and sprint close. Failed setup rolls back its worktree and new branch; failed teardown
warns and still cleans up; failed lifecycle commands refuse before the guarded step.
Free patches keep their worktrees until post-merge and emit no lifecycle events.

Upgraders: move system.md's Worktree bootstrap/teardown lines into the config keys.
Keep lifecycle_command as a shell line; move preflight to the start of the sprint hook.
Projects bound their own commands and make them tolerate retries.
A setup killed mid-run reruns in its worktree before any agent starts; a red setup
removes only a worktree it created. Hooks that scan no secrets should adopt the
template's gitleaks jobs: setup adds them only to new repositories.

## v1.0.2

Codex SessionStart now has room for a whole constraints file up to the 4,500-byte
cap. PROCESS is shorter and keeps every command path in order; Design lenses now
live in the four reviewing charters. The hook budget is 9,900 bytes, with 100
bytes of margin under Codex's measured limit.

Upgraders: trim `.xp/constraints.md` files above 4,500 UTF-8 bytes to the cap.

## v1.0.1

README now gives existing 0.x projects an ordered upgrade path for both harnesses,
configuration, hooks, open cards and constraints. The Configuration table marks
`versioning` as required instead of calling `off` the default.

- Fix: `story land` and `free land` crashed with `KeyError: 'id'` in any data root a 0.x
  plugin had used, because both wrote `closes.jsonl` in different shapes. v1 now records
  landed stories in `landed.jsonl` and never reads the 0.x file.

## v1.0.0 — the light touch

A rewrite by deletion. The card, an implementing agent, Git, independent fresh-context
review, and the project's own tests are the whole process; everything that certified the
relationships between them is gone: ready credentials and card digests, plan acceptance
receipts, handoff checkpoints and resume, Verify logs and receipts, acknowledge-validation,
salvage and repair, finding-triage ledgers, tier legs and coverage pins, overlap refusals,
timing, the card refresher and the four sprint-review seats. Shipped Python 13,486 → 2,194; tests 48,473 → 1,855.

Breaking, and no state migrates. Finish any in-flight sprint on 0.36.x before installing.

Walked before release in a scratch project: a full sprint (slate review, open, a two-file
story with a QUESTION stop and resume, story land, three-angle sprint review with a fix
pass, sprint land, post-merge tag) on Claude Sonnet and again on Codex, then a free patch
through its patch tag, and every record command. One story cost four agent launches and
under a dollar.

- One entry point, `xp.py`: `setup | recover | sprint plan|open|review|land|post-merge |
  story <id> | story review|land <id> | free <slug> | free land|post-merge <slug> |
  bug | debt | note | resolve`. Every subcommand answers `--help`; every refusal names the
  next action.
- A story is an idempotent walk over `<data>/stories/<id>/`: planner, plan reviewer,
  executor, reviewer run only when their file is missing. Re-run after any edit; delete a
  stage's file to repeat it. A `QUESTION:` from the plan reviewer stops the story until the lead answers it
  in the card and deletes the line.
- Agents edit the card and plan in place. No lock but the plan.md append lock.
- `Acceptance:` replaces `Verify:` on the card: one shell line, Gherkin recommended. A
  falsifier is a shell line too, run once at filing and once at resolve; the plugin never
  reruns the set. A line that exits 127 is a typo, not a red.
- Hooks own every test. `.xp/config.yml` has no `tests:`; the scaffolded hooks carry
  pre-commit, pre-push, `sprint` and `nightly` commands, and refuse while one reads EDIT-ME.
  The plugin runs only a card's Acceptance (on the trial-merged tree at land) and the
  `sprint` hook (once at sprint land; again at post-merge only if the merged tree differs).
- A lead commit after a review never forces another review. Land lists it as unreviewed;
  the sprint review is the net.
- The card as spawned is kept at `stories/<id>/card.md`; the reviewer and land show the
  diff against it and the merge body names the fields that changed. Nothing refuses on it.
- A review records the commit it covered (`reviewed: <sha>`); a later commit reruns only
  the reviewer and lands listed as unreviewed, whatever happens to the review file.
- Post-merge accepts squash- and rebase-merged PRs and says so; merge commits are
  preferred. A post-merge interrupted after its tag finishes on rerun.
- The sprint hook runs with every `LEFTHOOK*` variable stripped, so the lead's shell
  cannot make lefthook skip the release suite.
- Four required seats (lead, planner, executor, reviewer) and four optional ones that fall
  back to their family (plan-reviewer, slate-reviewer, angle-reviewer, fixer). Seven
  charters of three sections each, one artifact per charter. Agents launch without the
  plugin dir and with `XP_AGENT` set, so the session-start injection stays silent for them
  and the bundle carries the prose once, on both harnesses.
- `templates/constraints.md` is eight items; the three new ones cap test growth: test at the
  outermost boundary once, tests cost what code costs, fault-inject a guard once.
- `versioning: on | off` is required and `off` is the template default: the project owns
  its versions and tags. `on` keeps the version wall and the tag; `version_files` is read
  only then. A consumer that tags today adds `versioning: on` as part of its first card.
- A sprint is sized by releasability, not a count: `sprint_cap` is gone.
- Removed config keys: `release`, `tests`, `full_legs`, `tier_coverage`, `tier_coverage_pins`,
  `preflight`, `lifecycle_command`, `profile_target`, `constraints_chars_cap`,
  `teardown_timeout`, `review`, and the seven extra role seats.

## v0.36.0 — lighter recovery and ordinary card corrections

- Store compact Git facts in recovery checkpoints and use readable numbered predecessor copies. Fixer and closer prompts carry relevant reports and diffs instead of serialized checkpoint inventories.
- Allow ordinary card corrections to continue completed work without a planning restart. Remove append-only Verify instructions; keep the smallest checks that cover current acceptance criteria. Explicit scope amendments remain separate.
- Use ordered `full_legs` as the full-test command authority, with `tests.full` retained for configurations without legs. Python and shell consumers share the resolver. Timing metadata is informational rather than a release gate.
- Preserve current Verify at free post-merge and interrupted failed-validation evidence across card corrections. Read legacy verdict-only close history without requiring invented review rounds.

Finish active story runs with their starting runtime. The repository's legs-only
configuration needs this version's full-command reader. This release does not
remove every repeated test run, review round or explicit-amendment restart; the
broader orchestration redesign remains separate.

## v0.35.2 — remove runtime scans

- Remove repository-wide runtime fingerprinting from planning, execution checkpoints, review and land. Ignored dependencies, generated output and test caches no longer replay completed work or block clean reviews; agents judge environmental relevance.
- Retain tracked Git source/index/HEAD boundaries, ancestry checks and plan/report/card artifact integrity. In-flight runs stay pinned to their starting plugin; fresh runs adopt this change.
- Supersede PR172 by removing the recursive scan rather than adding dependency metadata workarounds.

## v0.35.1 — opt-in model acceptance

Repository test policy now excludes real-agent planning walks from ordinary
pytest, commit, push and sprint-close tiers. The explicit native tier retains
the Claude and Codex acceptance cases.

## v0.35.0 — a shorter path from plan to release

Existing plans, work records and project role mappings remain usable. Finish active
runs with the plugin version that started them; this release does not translate
in-flight receipts. Git hooks remain the enforcement boundary.

ONE PLANNING HANDOFF. The planner checks current code; one independent plan review
corrects the work. Accepted changes proceed to execution. Unanswered human choices
stop with the reviewed work preserved. Sprint capacity advises the lead, and opening
records the sprint without running close checks. The separate card refresher,
readiness handshake and persisted review-depth machinery are removed.

RESUME THE UNFINISHED WORK. One checkpoint retains completed stages and artifacts.
Interrupted work resumes where needed without demanding a new executor commit or
replaying completed agents. A solution review conditionally buys one committing
fixer and one narrow closer. Remaining findings return to the lead for judgment.

CLOSE THE SHIPPING TREE. Sprint review judges integration and current unresolved
obligations. Only open falsifiers recur; resolved records remain historical evidence
and the regression suite owns coverage. Release preparation is distinct from release:
post-merge validates the actual shipping tree before publishing the tag and record.
Narrative retros live with the external project data.

ONE PUBLIC LIFECYCLE ENTRY POINT. `xp.py` exposes sprint, story, free-patch and
milestone actions. Saved `close.py` and `open_sprint.py` commands delegate to the same
owners; retired replay commands give recovery guidance. Preview commands do not run
gates or mutate lifecycle state. SessionStart and explicit recovery refresh the
installed-plugin pointer. Advisory shell-policing and stop hooks are removed.

## v0.34.0 — amendments confirm the work they change

No hook setup change is required. Accepted plan-review edits proceed directly;
explicit unanswered human choices still stop execution.

PLAN REVIEW MOVES THE WORK FORWARD. Reviewer changes to the card and plan remain
bound to their findings and are handed to execution without reopening review.
Later lead amendments receive a fresh confirm/replan/block judgment before a new
planner is launched. A confirmed existing plan retains its strategy; explicit
replanning preserves the predecessor and buys a replacement plan.

COMPLETED IMPLEMENTATION CAN SURVIVE AN AMENDMENT. An intact committed completion,
successful stage evidence and a fresh implementation judgment allow an evidence-only
amendment to reuse the executor's work. Changed requirements, moved or dirty trees,
invalid evidence and unresolved blockers reach the required implementation or gates.
Independent diff review and post-review Verify remain required.

RESUME PREVIEW FOLLOWS LIVE EXECUTION. Dry-run validates current findings and shows
the selected confirmation, replan, executor or completion-reuse path without changing
card, plan, handoff or worktree state. It names unavailable future findings and pending
gates instead of fabricating a prompt or running those gates. Stale findings refuse
with the same recovery as live resume.


## v0.33.0 — findings decided, designs justified, reds preserved

No hook setup change is required. Historical review reports remain readable;
new diff reports carry an explicit disposition for every finding.

FINDINGS GET A DECISION. Close reports distinguish fixed, blocking, dropped with
a reason, and exceptional debt with a record reference and both retention bars.
Legacy reports remain visible for judgment without being rewritten. Sprint close
surfaces open debt and unresolved findings alongside genuine process notes.
Lead fixes still require their confirming review.

DESIGN REVIEW USES PRESENT COSTS. Shared guidance asks about responsibilities and
boundaries, contracts and authoritative knowledge, and necessary complexity.
A design finding names affected code, a current cost or failure, the XP value,
and the cheapest sufficient improvement. Preparatory refactoring is conditional
on making the required change safer or simpler, with unchanged behavior checks.

HUMAN QUESTIONS STOP EXECUTION. Plan review carries an explicit nullable question;
an unanswered choice stops execution even when the reviewer also makes justified
plan edits. Malformed or contradictory dispositions refuse. Answered amendments
can resume through fresh review and hand current findings to the executor;
unanswered capped rounds remain stopped. Historical blocked reports remain
recoverable without certifying a legacy nominal success that contains a question.

VERIFY EVIDENCE SURVIVES A RED. Each post-review or repair invocation keeps
separate stdout/stderr bytes and a manifest naming the command, tested head/tree,
phase and outcome under the consuming project's data root. Output remains live;
bounded refusals retain a reachable locator. A rerun creates a new record and
preserves earlier evidence. Old green receipts are invalidated before execution,
and logging failures refuse rather than certifying success. Exited commands do
not hang on descendants retaining their pipes. The existing same-tree flake and
confirming-review rules remain.

The repository's slow-test registry now refuses stale entries during whole-suite
collection while preserving partial selections.

## v0.32.1 — a trunk backmerge after a sprint review costs no round where it touched nothing the sprint wrote

No setup change is needed on upgrade. Rounds recorded before this release carry no
base, so they keep the old behaviour until the next round is recorded.

A DISJOINT TRUNK BACKMERGE NO LONGER COSTS A SPRINT REVIEW ROUND (#154). Each
completed sprint round now records the trunk merge base it reviewed. At `sprint
land`, paths that changed on released trunk since that base are exempt from
the post-review delta when the sprint changed them neither at HEAD nor in the
reviewed round. HEAD then holds trunk's own content for them. Land prints
them with the trunk range on their own line. Gate files, lead commits, shared
files and conflict resolutions that drop reviewed sprint work still refuse. A
refusal now names why no exemption applied: missing base, unresolvable base, or
a base that is not an ancestor. A confirming round that is still owed reads
the delta without those trunk-only paths, and names the range it left out.
Round 1 and the full-tier trial merge are unchanged.

STORY LAND NO LONGER ACCEPTS A TAKE-THEIRS BACKMERGE OVER REVIEWED WORK. A story
whose reviewed change was discarded by resolving a trunk conflict to trunk's side
used to land with nothing refused. The file is now counted as shared, so land
refuses and names it.

## v0.32.0 — reviewed plans reach execution; recovery works after a plugin move

No setup change is needed on upgrade. The plugin's hook commands are unchanged.

PLAN REVIEW FINDINGS REACH THE FIRST EXECUTOR. After a multi-file story's plan review,
the executor receives the current findings and the card path. It can run repeatable
tests the review found, add touched paths to `Files:`, append those checks to
`Verify:`, and use the locked `card-snapshot` / `edit-card` route. Scope and AC
changes still go to the lead. This removes the extra executor restart when the
review discovers an omitted test or file.

SESSIONSTART PRINTS AN EXECUTABLE RECOVERY COMMAND AFTER A PLUGIN MOVE. The
banner retains `python3 <installed script> recover` even when the installed root
changes. Less useful banner text and a repeated root in the move notice were
trimmed to stay inside the 9,500-byte output budget. The explicit project-data
BEGIN/END fence remains. The lead-profile check now isolates its data root, so
running it from a worktree cannot rewrite the consuming project's `env.json`.

## v0.31.2 — a red review round a later round covers is set aside by land, not by hand

No action needed on upgrade: the hook commands are unchanged.

LAND SETS ASIDE A COVERED RED ROUND (#148). When a review's Verify redded with no blocking finding
and a later review then recorded a round, land refused on the first round's set-aside launch
marker and told the lead to delete it by hand. Land now moves such a marker, only when it carries a
Verify red AND the recorded round's shown tree contains the tree it redded on, to
`reports/<id>.COVERED-round-<n>.launch`, prints what it moved and the covering round, and proceeds.
The move happens after the merge (for a free patch, after its PR opens); a failed move is reported
for the lead to finish, never a lost close. A dry run prints `would set aside` and moves nothing. An uncovered red round, a killed
review's marker and the canonical launch marker still refuse as before. Markers left by stories
that already landed are not touched.

## v0.31.1 — a broken environment refuses before the reviewer, not after Verify

No action needed on upgrade: the hook commands are unchanged.

PREFLIGHT NOW GUARDS REVIEW, SALVAGE AND REPAIR (#148). A Verify that needs the developer's
environment (exported variables, a running service) could red before any test ran, leaving the
review round unrecorded; repair then refused the green rerun as a flake and demanded a whole new
review. `preflight:` now also runs when story or free review starts (before the reviewer launches,
so spawn's review stage is covered), before `salvage` re-records a round, and before `repair`
reruns Verify. A red one refuses and writes no launch marker, round or receipt; make it name what
is missing (e.g. a check that each required variable is set). A refused review stage no longer
makes spawn report "DIED (harness rc 2)". Every preflight site now refuses when a green preflight
changes the working tree.

## v0.31.0 — a project checks its environment before the expensive gates

No action needed on upgrade: the hook commands are unchanged. One new option is yours to adopt
(`preflight:`), and one refusal widened (a diverged trunk).

A PROJECT'S PREFLIGHT RUNS BEFORE EVERY EXPENSIVE GATE (#143). Set `preflight: <command>` in
`.xp/config.yml` to a seconds-scale environment check (dependencies installed, a service up). It
runs every time, with no receipt, before the first gate of story land, free land, sprint land (every
attempt, even when every leg's receipt is reused) and `close.py sprint <id> start` (only when the
falsifier batch runs). A red one shows its output and refuses naming the command and exit code; it
files no record, writes no land-red file and no receipt. Land prints its wall time and warns, never
fails, above 60s. A green preflight that leaves the working tree dirty (a changed or untracked
file) is refused before any gate, so gates and falsifiers judge the committed tree. It parses like
a Verify line: unquoted `&&` chains, no other shell syntax, and a malformed one refuses in every
dry run and entry point, naming the key. Dry runs list it first and run nothing. Absent or empty, nothing runs. `/xp-setup` offers it. The plugin's own pre-review
checks, formerly called "Preflight" in story-close, are renamed "Pre-check".

A DIVERGED LOCAL TRUNK IS REFUSED LIKE ONE THAT FELL BEHIND. v0.30.1 refused a local trunk strictly
behind `origin/<trunk>`; one with commits on BOTH sides passed and took a stale fork point, so pr-mode
land saw every file origin changed as an overlap, and a diverged sprint branch landed only to have
its push rejected after the ledger was written. Review and land now refuse unless the local trunk
equals origin or is ahead of it, naming both counts and `git -C <tree> merge origin/<trunk>` (a merge,
not a rebase: a rebase drops land's story merges and orphans the commits `closes.jsonl` records).

## v0.30.1 — a stale local trunk is refused, never compared

No action needed on upgrade: the hook commands are unchanged.

A STALE LOCAL TRUNK NO LONGER MAKES EVERY TRUNK FILE A COLLISION (#145). Review and land took the
fork point from the local trunk branch while pr-mode land merged and compared `origin/<trunk>`. With
the local branch behind origin, every file trunk had changed looked like an overlap, merging and
reviewing again could not clear it, and a later pull still asked for one more round. Story and free
review and land, and sprint review, now refuse when the local trunk is strictly behind
`origin/<trunk>`, naming the fast-forward to run: in the checkout that holds trunk, or
`git fetch origin <trunk>:<trunk>` when none does. No round records a stale fork point. A local
trunk ahead of origin, such as an unpushed sprint branch, is not refused. A missing local trunk is
refused with the same fetch instead of a traceback.

EVERY REFUSAL IS THE LAST LINE. `close.py` refusals flush stdout before writing, so with output
redirected to a file, the refusal no longer prints above lines written before it.

## v0.30.0 — a land-time red costs the gate that failed, not another review

No action needed on upgrade: the hook commands are unchanged. Three new options are yours to adopt
(below: `Verify reads:`, `full_legs:`), and two behaviours changed that a project should know about
(the story tier at executor handback, and a Verify skipped on an unchanged tree).

A VERSION BUMP IS NEVER AN OVERLAP (#135). Free land's trunk-moved and overlap checks no longer
refuse on a `version_files` path when BOTH sides changed only its version; any other edit in that
file (a dependency, say) still counts. The free-land version wall now also compares against the
version in trunk's manifest, not only the latest tag, so a second free release in the window before
the first one's tag is cut can no longer land under the same version.

THE CHEAP TIER RUNS FIRST (#138). Story and free land run `tests.story` before the card's Verify and
stop at the first red. Sprint land is unchanged.

A FAILED PUSH ENDS WITH ONE REFUSAL (#136, #141). A failed `git push`, `gh pr create` or `gh pr merge`
at story, free or sprint land now ends with one `refused:` line naming the command (a `--body` value is
elided) and its exit code, under the last lines of its stderr, printed after any review disclosure.
When a local-mode trunk push fails after a merge that changed a dependency manifest, lockfile or
`patches/` path, the report lists those paths, names the checkout that pushed, and says to refresh
dependencies there and re-run the push.

A NARROW FIX AFTER A LAND-TIME RED IS A REPAIR (#137). When land reds on Verify or the story tier
after a recorded round with no blocking finding, it records what `repair` needs; a fix inside the
reviewed paths and the card's Files, followed by `close.py <leg> repair` and land, no longer costs a
confirming review round. Repairs accumulate on the round and are named in the merge body. The
story-close and free-close skills say so.

THE EXECUTOR HANDS BACK A TREE THE STORY TIER HAS JUDGED (#139). After the executor hands back, spawn
runs `tests.story` in its worktree before the reviewer. On red, it re-launches the executor once with
the red command and its output; a second red stops. A tier that cannot run (exit 127) stops at once;
an unset tier is reported and skipped. EXECUTOR.md tells the executor to run the story tier itself
too, so a story pays one extra tier run in exchange for fewer relaunches.

A CARD WHOSE FILES MOVED AFTER ITS REFRESH DOES NOT SPAWN (#140). Spawn refuses a [ready] card when a
declared Files path changed since its card refresh (a predecessor landed on it), naming the path and
the recovery: refresh, then spawn, or `spawn.py amend` if the refresh changed the card. Free cards
and `spawn.py resume` are exempt. Refresh messages no longer tell a [ready] card to run `spawn.py ready`.

LAND DOES NOT RE-RUN A VERIFY THE REVIEW PASSED (#142). A green review-time Verify records its
commands and the tree it ran on. Land skips Verify when it would gate that same tree with the same
commands. NEW, OPTIONAL: a card may carry `Verify reads: <pathspecs>` naming what its Verify depends
on; land then also skips when the story is unchanged since that receipt and the trunk merge touched
no declared path. Land always says which skip applied, or why it ran. TRADE TO KNOW: on an unchanged
tree land now trusts the review's result even when Verify depends on state outside the repo
(environment, services, untracked tools); a Verify like that should not rely on the skip. A
malformed `Verify reads:` line is refused at `spawn.py ready` and amend.

NEW OPTIONS ARE NOW DISCOVERABLE. `/xp-setup` copies the card template into a project once, so later
card fields never reached an existing project. The slate review now reads the SHIPPED template and
names, per card, any optional field that would pay there, as a noted candidate that never reds a
card. `/xp-setup` also explains `full_legs:`: split the full tier into named legs and a failed sprint
land re-runs only the legs that were not green on that tree.

## v0.29.2 — a one-file card's executor is no longer sent to a plan that does not exist

No action needed on upgrade: the hook commands are unchanged.

A ONE-FILE CARD'S EXECUTOR NO LONGER STOPS ON A MISSING PLAN (#133). Spawn skips the planner and
plan review for a card with one `Files:` entry, but the executor brief still told it to re-read
the reviewed plan at a path that was never written, and a literal executor handed back as blocked
on absent authority. A one-file card's brief now says there is no execution plan by design and the
card is the authority; a multi-file card's brief still names the reviewed plan. The brief also says
story close, review and land belong to the lead, so an executor stops after its green commit.

A MOVED PLUGIN ROOT KEEPS THE RECOVER COMMAND. When the plugin root moved, SessionStart shortened
the banner to fit the move notice under Codex's output budget and dropped `recover:` with it. The
shortened banner now keeps `recover: session_start.py recover`; the move notice names the new root
the script lives under.

## v0.29.1 — a slate reviewer that dies after its verdict has spent its round

No action needed on upgrade: the hook commands are unchanged.

THE SLATE-REVIEW CAP CAN NO LONGER BE EXCEEDED BY A REVIEWER THAT ERRORS LATE (#130). A round
whose reviewer exited with an error was archived as `round-N.failed-K.md` and not counted, even
when its findings were complete, so the lead could act on them and still get a third run under a
cap of two. Now a round whose findings carry a `## <id> — RED|GREEN` heading for every card on the
slate plus `## Slate — RED|GREEN` counts even though the reviewer errored: it is kept as
`round-N.md`, and the error is still reported along with where the verdict is and that it spent
the round. A dead round with no verdict, or with any card's heading missing, is still archived and
not counted, so dead reviewers still cannot lock a slate out. A reviewer that changed the
repository or the slate is still refused whatever it wrote. Plan review and card refresh are
unchanged.

## v0.29.0 — a release costs one review, and a card that only grew never refuses a land

No action needed on upgrade: the hook commands are unchanged.

A RELEASE BUMP NO LONGER BUYS A CONFIRMING ROUND (#128). `close.py sprint <id> review` now checks
the manifests named by `version_files` against the next tag's version before it launches any
stage, and refuses, naming each file, its version and the target, so the bump happens before the
round is bought. It skips under `versioning: off`, `version_files: none` and an unset
`version_files`: versioning is supported, never forced. Sprint land also treats a post-review
delta as covered when every changed path is `.xp/` prose (as before) or a release bump: a
`version_files` manifest whose only change is its top-level `"version"`, set to the next tag's
version, or `CHANGELOG.md` gaining one added section whose heading names that version. Anything
else, any gate file, `versioning: off` or a latest tag that cannot be bumped still refuses. Free
land now runs the same version check before its trial merge (and in `--dry-run`), so an unbumped
free-patch PR no longer merges only to be refused when the tag is cut.

A CARD THAT ONLY GREW AFTER ITS PLAN REVIEW NO LONGER REFUSES (field report from a consuming
project: 3 of 5 stories refused at land). The executor charter tells agents to extend `Files:`
when a size cap forces an extraction, and every such edit used to refuse land, spawn resume and
free post-merge with "edited after its plan review". A card whose only changes are added `Files:`
paths (across the whole wrapped field) and/or its `Verify:` line extended with ` && <more>` is now
reported, not refused: land runs the extended Verify, so it checks more, never less. Adding a
`.xp/` or gate path, removing a path, or any other edit still refuses and still needs
`spawn.py amend`. `close.py review` now runs the same check before it spawns a reviewer, so a
refusable edit is caught before the review is paid for.

A SLATE REVIEW THAT DIES AFTER THE SPRINT OPENS IS NO LONGER THE NEXT ACTION (#122). Once the
sprint branch is recorded, recovery skips a dead slate-review marker and names the next card; a
running review still leads. Rerunning a capped slate review on an open sprint now says the dead
attempt owes nothing. A review that ends without a verdict names the rerun command from the
current install, not the path of the install that launched it.

## v0.28.0 — resume the legs already green, and measure where the time goes

No action needed on upgrade: the hook commands are unchanged.

A FAILED SPRINT LAND RE-RUNS ONLY THE LEGS THAT WERE NOT GREEN (#109). Declare an optional
`full_legs:` block of ordered `name: command` lines in `.xp/config.yml`. `tests.full` must equal
those commands joined with ` && `, which keeps hooks, tier-coverage pins and falsifier coverage
unchanged. Sprint land then runs each leg in order, stops at the first red, and records every
attempt per leg against the tree. Landing again on the same tree reuses every leg whose latest
outcome there is passed or reused, and runs the rest. The receipt passes only when every declared
leg passed or was reused on that tree. Land output and the release PR list each leg as ran or
reused. Land refuses a duplicate or reserved (`land`, `start`) leg name, or a `tests.full` that is
not the join, before it reads history or runs anything, in `--dry-run` too. A leg killed by a
signal, or one that could not run, records nothing, and earlier legs stay reusable. Legs share no
shell state, so a chain that passes a shell variable between pieces must stay one leg. Without
`full_legs`, nothing changes.

EVERY AGENT RUN GETS ITS OWN LOG, AND THE CLOSE SHOWS WHERE THE TIME WENT (#114). Each agent,
slate, plan and card-refresh run now starts a fresh log at its usual path. The previous run is
kept gzipped as `<name>.1.gz` through `.3.gz`, so shared role logs no longer grow without bound
(one had reached 31 MB). Concurrent runs that share a log id never rotate each other's live file:
a run that finds the log held appends under a spawn header, as before. Refusal tails read only the
end of the file. Agent runs, story-land gates, milestone Done-when commands and the sprint-close
falsifier batch each append one line to `<data>/timing.jsonl`: kind, name, UTC start and end,
monotonic seconds, outcome. A failed ledger write only warns. `close.py sprint <id> start` prints
the timing so far, and sprint post-merge prints the complete cycle: each event, calendar time,
active time (overlapping runs counted once), and idle gaps over 10 minutes (awaiting a human or CI,
which are not told apart). The window starts at the previous release. Release records now carry
`released_at`; older ones fall back to their tag's date.

## v0.27.0 — a dead attempt is not live work, a repaired Verify is not a new review

No action needed on upgrade: the hook commands are unchanged, so Codex does not ask for a
`/hooks` re-review.

A REPAIRED VERIFY NO LONGER COSTS A SECOND BROAD REVIEW (#118). When a story or free review
completes without blocking findings but the card's Verify is red on the reviewed tree, fix the
defect, commit, and run `close.py story <id> repair` (or `close.py free <slug> repair`). It records
the round only when all of these hold:
- the card is unchanged since the review launched, and the tree is clean;
- every path the repair touches was in the range the review saw or in the card's Files;
- no gate file is touched;
- the card's exact Verify is green on the repaired HEAD.

Land then lists the reviewer's patch as the reviewer's work and the repair as commits merged
unreviewed. The round records the repair range, its paths, the Verify command and the result. An
accepted repair owes no confirming round, an exception now written into the stopping rule; every
other lead fix still owes one. Refusals name their condition and next step. A dirty tree or a
still-red Verify means fix it and repair again. A repair that changes nothing (an empty commit, or
a green rerun of the reviewed tree) is a flake, not a repair, and it refuses. Out-of-bound paths,
a changed card and missing or unreadable launch records mean review again.

AN ABANDONED SLATE REVIEW NO LONGER READS AS LIVE WORK (#122). Session recovery now reports a slate
review as running when its process is alive and incomplete when it is dead. Once the sprint is
released it reports nothing. Opening a sprint retires a dead slate-review marker, marks it
superseded with a reason and timestamp, and archives the half-written findings it was hiding, so
the two-round cap counts exactly what it counted before. A slate review that is still running
refuses the open before the `sprint-open` hook runs. NOT SHIPPED: a `--cancel` for a running
review. The reviewer agent runs in its own process session, so stopping the runner would orphan it.
A slate review that dies after the sprint has opened still reads as incomplete until release.

OPEN A SPRINT WITHOUT TYPING CLOSE (#124). `open_sprint.py <id>` opens a sprint from its freshly
cut branch and never runs close checks. It refuses, and names what comes next, when every story is
already done, when the sprint is already open, or when another sprint's branch is recorded. It runs
the `sprint-open` hook from any subdirectory. `/create-sprint` names it. `close.py sprint <id> start`
still works unchanged.

## v0.26.0 — nothing is lost to an upgrade, a card edit or one broken container

CODEX USERS: RE-REVIEW `/hooks` ONCE AFTER UPGRADING. This release rewrites all four hook
commands. Codex records hook trust against each hook's current hash, so changed hooks are
skipped until trusted, silently, per Codex's documented behaviour. Run `/hooks` and approve the
xp-plugin hooks once; later upgrades that leave the commands unchanged need nothing.

A PLUGIN UPGRADE NO LONGER BREAKS A LIVE SESSION'S HOOKS (#121). A session fixes the plugin
root to one versioned cache directory. When an upgrade deletes it, every hook used to fail with
`can't open file`, and Codex reported the Stop and PostToolUse hooks as BLOCKED, so the
session stalled at every turn. Each hook command now runs its own script while its root exists.
If the root is gone, it runs the same script from the newest installed version that has it
(numeric version order) and says so on stderr. The script's stdout and exit status reach the
harness unchanged. With no usable version it exits 0 with a message. Walked on codex-cli
0.155.1: a session pinned to one version had that version deleted and replaced mid-turn, and
every hook still completed; the same walk on v0.25.0's commands reproduced the failure.

A CARD EDIT NO LONGER THROWS AWAY A FINISHED REVIEW (#113). A story or free review whose card
changes while its reviewer runs is stopped within seconds instead of at the end. It records no
round (a cancelled review covered nothing), says CANCELLED and why, and keeps what the reviewer
left under a cancelled name. A clean, unmoved tree clears its launch marker, so land is not
blocked; if the reviewer left the tree dirty or moved HEAD, the marker stays and land refuses
until salvage. The watcher cancels only when two reads agree on a readable, different card, so
an editor's half-written plan never cancels a review. Plan reviews and planners are never
cancelled.

SALVAGE NO LONGER OFFERS A RESET OVER WORK IT DID NOT DO (#123). Once HEAD has moved past a
review's launch head, salvage offers no `git reset --hard` or restore of that head in any
wording, no longer calls the range "the reviewer's work", and names the commits in range with
the recovery: inspect the saved report and patch, remove the named launch marker, re-run land.

LAND CHECKS THE RELEASE VERSION FIRST (#119). A versioned project's manifest that is stale or
does not match the next tag now refuses at `land`, before any falsifier or full-tier command
runs, in `--dry-run` too — not at post-merge. `versioning: off` still never consults
`version_files`.

ONE BROKEN ENVIRONMENT NO LONGER FILES A BUG (#120). The sprint falsifier batch files a bug
record only when exactly one distinct command reds and it actually ran. Several reds together,
or a command that could not run (exit 126 or 127), still REFUSE with every command's output and
every source record, file nothing, and name `work.py bug` for the lead to file after triage. The
combined multi-command bug record is gone.

## v0.25.0 — the close wall: run the expensive proof once, and never buy an answer twice

UPGRADING MOVES THE FULL TIER. `close.py sprint <id> start` no longer runs the full tier
or writes a receipt: it runs the standalone falsifiers and prints the notes and retro
template. `land` runs the full tier ONCE, on the shipping tree after review, together
with every falsifier the tier covers (#108). Measured in the field before this change:
~3h20m of two consecutive closes was the same full tier passing twice. A falsifier batch
that dirties the tree still refuses at start. Re-entering start no longer deletes a
receipt land wrote.

WHAT A RE-ENTERED CLOSE KEEPS (#109). Land records every tier attempt in a
`full_tier_history` beside the receipt — command, tree, UTC start and end, a monotonic
duration, and passed/failed/reused. A pass is reused only while it is the latest outcome
for its tree; a later failure on the same tree is never re-promoted. A tier killed by a
signal is refused as interrupted and records no failure. Falsifiers start deferred to the
tier are recorded, so a review fixer that changes tier coverage cannot leave one run by
neither leg. The per-leg protocol and waiver lines of #109 are NOT met.

SPRINT REVIEW RUNS ITS LEGS AT ONCE (#110). Every finder starts together, then every
verifier batch; fixer and closer stay serial. The recorded stage order is the declared
order whatever the completion order, so resume is unchanged. Each concurrent leg streams to
its own log (`logs/sprint-find-<angle>-review.log`, `sprint-verify-<n>-review.log`) and
its result reaches the lead under a `--- <stage> ---` label. Ctrl-C stops every running
leg. A finder that moves HEAD or dirties the tree still refuses the round, unattributed.
Verifier fan-out stays bounded by `review.verify_batches`.

A REFRESH WITH NOTHING TO CHECK DOES NOT RUN (#106). A card that declares a path absent at
HEAD — a file the story will create — no longer launches a refresher agent at
`slate_review.py --refresh` or `spawn.py amend`; the receipt covers it by construction. A
re-minted receipt keeps the HEAD the refresher actually read.

The slate reviewer no longer builds a card's change in a disposable copy (its Mutation
check is retired): it reads and runs the checkout as it is.

## v0.24.0 — the field's bills: five refusals that were warnings, and a review that resumes

UPGRADING CHANGES WHAT REFUSES. Five paths that previously succeeded or warned now
refuse, and a consuming project's close can stop where it did not before:
  - `land` REFUSES over unrecorded review rounds instead of warning and proceeding
    (#105). The warning named `salvage` as the remedy and then flipped the card to
    [done], which salvage refuses — a one-way door that left a round permanently
    missing from `closes.jsonl`. It now refuses while the card is still [in-progress].
  - Slate review and execution-plan review CAP AT TWO ROUNDS (#111), refusing a third
    without launching a reviewer, whatever the last report said. Round 2 now carries
    round 1's findings, which nothing did before.
  - A second card refresh REFUSES when neither a declared path nor its HEAD state has
    moved, and names the ordering instead: finish the card's edits, THEN refresh once,
    THEN `spawn.py ready`. A lead edit re-mints the receipt with no agent run.
  - `spawn.py amend` now requires a refresh receipt covering the amended card's
    declared paths; it previously rewrote the credential with no check at all.
  - `post-merge` gains a distinct refusal for a squash- or rebase-merged release,
    which the recorded SHA cannot be an ancestor of, and names the recovery.

WHAT GOT FASTER. A sprint review whose stage dies now RESUMES the round it was in
(#107): validated finder and verifier reports are reused, the output names each stage
it reused and why the next cannot be, and it continues at the first missing stage
instead of opening a fresh round and re-running the whole fanout. Verified against a
real provider capacity failure during this sprint's own close, not a staged one.

FIXED. `post-merge` validates the recorded release-head SHA rather than requiring a
local branch ref, so `gh pr merge --delete-branch` no longer makes a merged sprint
look unmerged (#115). The plugin-enablement probe gets a realistic budget and one
bounded retry ON THE SPAWN PATH ONLY — the SessionStart hook keeps its 8s under
hooks.json's declared 10s ceiling, because widening it there kills the hook (#116).
A review on a dirty tree no longer leaks a stash entry per run, and a review that
passed is no longer discarded because restoring that tree failed (#102). A killed
foreground plan review leaves a marker carrying its next action. A refused card
refresh archives its round instead of leaving it countable and readable.

## v0.23.18 — no plugin change; this repo's own falsifier corpus

THE SHIPPED PLUGIN IS BYTE-IDENTICAL TO v0.23.17. Nothing under `plugins/xp-plugin/`
changed. The version moves only because a tag whose manifest names a different version
ships the previously cached copy under the new name, so the two are kept in step.
Upgrading gains a consuming project nothing; skipping it costs nothing.

What changed is this repo's own test infrastructure. Seven falsifier scripts answering
to no live record are deleted, and `check_falsifier_node_ids.py` now constructs the
correspondence between `tests/scripts/` and work.md's live records instead of trusting
a hand-kept list — it names an orphan rather than deleting it, and distinguishes a
script that FAILED from one that could not RUN. One of the seven,
`falsifier_land_undeclared_files.py`, had been asserting that land refuses undeclared
source paths, which v0.23.15 deliberately changed to a report: a filed falsifier reding
against shipped intent sends the next close chasing a defect that does not exist.

The slow-test partition was also re-measured. It had gone stale since 2026-09-03, so
the commit gate had drifted to 1,371 tests and 187.5s against its 180s ceiling while
per-test cost stayed green. Re-running the census at the unchanged 1.0s threshold put
it back to 1,105 tests and 68.3s. Neither declared bound moved.

## v0.23.17 — a refusal names an action that can succeed

Eight shipped refusals sent the operator somewhere that could not work, or collapsed
states JUDGMENT keeps distinct. Each now names a next action that succeeds, and each
is pinned by a test that constructs its condition:

- A plan read failure after review is reported as a read failure naming the path and
  the rerun, not as the reviewer's content error.
- `spawn.py`'s already-spawned refusal and `close.py free`'s advice both name
  `spawn.py resume`, ending a two-leg loop.
- The salvage and review aborts distinguish a commit close.py authored from one the
  lead made, by ancestry rather than by head equality, and never offer a destructive
  reset for close.py's own work — including where the rollback that would have
  undone it has itself just failed.
- A refused diff-review leg records the refusal text in `handoff.json`, not a pointer
  to stdout the lead may no longer have; the reviewer log and the refusal are capped
  separately so a megabyte log cannot evict the cause.
- The slate-review and card-refresh lifecycle refusals name their own state instead of
  collapsing into "ended without a verdict".
- A deliberate human-only stop is distinguished from a dead teammate.
- SessionStart's released-sprint line names the command that carries a card forward,
  and `/create-sprint` says how.
- The card-budget report names a contributor the author can change.

No refusal changed what it decides.

## v0.23.16 — the push secret scan cannot be skipped

The scaffolded lefthook pre-push secrets arm moves from a `commands:` entry to an
ordered `script:` job. Lefthook's push-file matching could elide the command
entirely: a push whose outgoing commits net to an empty diff printed
`secrets (skip) no matching push files`, exited 0, and published the secret still
sitting in an earlier commit. Scripts have no file matching to elide, so the scan
now runs on every push; `use_stdin: true` and `"$1"` keep Git's ref stream and the
destination remote reaching `secrets_scan_push`, and `gitleaks --verbose` names the
commit the secret is in. The scan also keeps its declared first position, ahead of
the tier it guards.

The `.githooks` variant never had this hole and is unchanged — it calls
`secrets_scan_push "$1"` directly. `setup.py` writes the new script for fresh
lefthook scaffolds, and refuses an already-scaffolded repo with migration steps
that name the template, its destination and `source_dir` — fired for any lefthook
config not already carrying the migrated `script:` job, read rather than assumed,
because unsure must not read as safe. A `script:`
job with no script file fails closed: the push refuses.

## v0.23.15 — Files maps the work; the diff is what shipped

Source paths beyond a card's `Files:` map now land and are named in the merge or PR
body, in the land preview, and — at story close, the leg that keeps one — in
`closes.jsonl`; undeclared `.xp/` paths still refuse. Active free-release
`version_files` remain silent exemptions. Ready receipts, exact-path semantics,
review scope, and test tiers are unchanged. This closes GitHub #97 by removing the
source-file fence rather than extending it with directory or glob semantics.

## v0.23.14 — the next action moves to recover, and HOME stops costing the profile

The lead profile no longer carries a `NEXT:` region. `recover` now recomputes the same
decision as its first region, before the digest, so even missing and unreadable plans
remain loud without charging every SessionStart for an unbounded card status. PROCESS's
first instruction names that path. Environment and install notices remain in
SessionStart because they report transitions consumed there and cannot be reconstructed
later without another state file.

Every absolute path the profile prints beneath HOME now uses `~`: the banner's recovery
command and data root, plus both roots in environment notices. The command remains
shell-executable, banner-derived script paths expand back to absolute paths, and
`XP_DATA=~/...` is accepted when a printed path is pasted back. Paths outside HOME stay
absolute. With the real 15 constraints and a 70-character data root beneath the same
HOME as the plugin, the last plugin-root length that delivers all constraints is now
248 characters in the binding moved-install arm and 489 in the ordinary arm. The live
marketplace root remains far below both boundaries, and the constraints allowance grew
from 4,578 to 4,749 bytes with the 4,576-byte floor unchanged.

## v0.23.13 — the lead's first line names the data root, and a long digest warns

The SessionStart banner now ends with `data: <root>`, the directory holding `plan.md`,
`work.md`, `session.md`, `plans/`, `worktrees/` and `closes.jsonl`. It was published
nowhere, so an agent could only re-derive it from a hash of the git common dir or find
a script that happened to print it. It is appended last on purpose: the trim that pays
for a moved-plugin notice keeps the banner's first field and the tail from its
delimiter on, so the field survives in exactly the sessions a moved install makes the
hunt likeliest. Its bytes come out of PROCESS.md, not the adopter's constraints
allowance, which the story left a byte better at 4,578 against the 4,576 floor.
What it does cost is the profile's tolerance for a long PLUGIN path in the ORDINARY
case, where the banner carries the recover path and the data root together:
measured, the last plugin root delivering every constraint falls from 374
characters to 299. The moved-install case, whose trimmed banner is the tighter one
of the two, does not move — 133 before, 134 now. Real install roots sit well under
either, and past them the cut stays loud: the notice names every rule it took.

A session digest over the 30-line bound is no longer withheld. `recover` prints a
WARNING naming the path, the count and the bound, and then the whole digest, staleness
prefix included. The bound was filed when the digest rode in the SessionStart profile
and evicted constraints from it; it rides only in `recover` now, where an over-long one
costs the regions after it at that call's own budget — a cost the lead can see. The
30-line target is unchanged, and an ABSENT digest stays distinct from an UNREADABLE one.

## v0.23.12 — a story lands only the files its card declares

GitHub #86. Nothing at story close compared the paths a story changed with its card's
`Files:` line, so an executor's undeclared files merged, and the Verify gates those
files trip never ran. Story and free land now refuse BEFORE any merge, push or PR when
the story's changes, from its merge-base to HEAD, add, modify or delete a path its
Files line does not name. The refusal lists every such path and the amend command, and
`--dry-run` prints the same refusal. The base is the one land already uses: trunk for
free work, the integration branch for a carded story. So trunk motion and sibling
stories merged into a sprint branch are never counted as this story's. The one
exemption is a free release's `version_files` manifests, since post-merge checks those
against the version. A changelog and every other release artifact must be declared.
Files entries are exact paths, with no directory or glob form.

## v0.23.11 — a record is resolved by the lead at close, on the landed tree

GitHub #89. The only resolve guidance any role received was JUDGMENT.md's "resolve —
substitutes a green falsifier", and every executor is handed JUDGMENT.md. So executors
resolved debts on their own judgment, before land, sometimes on falsifiers their card or
plan review had ruled out. Parallel lanes then went red on each other's node ids through
the shared ledger. The bullet now reads "lead only, at close, on landed tree". Prose
only: `work.py resolve` does not refuse by role, and land does not check which
falsifier a resolve used.

## v0.23.10 — the depth a plan review assigns is the depth the story is reviewed at

GitHub #87. The plan reviewer owns a story's close-review depth and writes
`Close review:` into the execution plan. The story reviewer weights its checks by that
depth, but its prompt carried only the plan.md card, so a raise to `deep` was recorded
and the review ran at the card's depth. The review prompt now carries a
`Close-review depth` section with the effective depth and who assigned it. That is the
deeper of the card and the reviewed plan, since a plan review can raise the depth but
never lower it. A plan draft that exists but cannot be read reviews `deep` and says so.
A story with no plan review uses the card's depth. The card is not rewritten, so its
minted digest, resume and land are unchanged.

## v0.23.9 — a sprint named 2b-11 opens, releases and reads back as released

GitHub #88. `close.py sprint` and `slate_review.py` took a sprint id as a string, but session start and the release record read it through `int()`. A
project naming its sprints like `2b-11` got `NEXT: recovery required — recorded branch
sprint-2b-11 is not named sprint-N` at every SessionStart. Its post-merge created the
tag, crashed writing the release record, and then refused to re-run because the tag
already existed. Session start now selects the heading whose id derives the recorded
branch, using the same rule close.py opens it by. With no branch recorded, a plan with
any non-numeric heading falls back to its last sprint heading, and the provenance line
says which rule chose. A release record is keyed by the id, so records for numeric
sprints are unchanged. Post-merge refuses an id that is not one safe path segment before
tagging, and removes the tag when the record write fails for any reason, so a failed
post-merge stays re-runnable.

## v0.23.8 — an amended card is re-planned before an executor runs on it

Bug f80395a2. `spawn.py amend` rewrote only the card credential, and resume
re-ran the planner and the execution plan review only when that review had
BLOCKED, so a card amended after a plan review that ran resumed straight to an
executor holding a plan reviewed against the old card. The executor stopped on
the contradiction, and amend-then-resume could not finish without the lead
steering the plan by hand. The handoff now records the card digest its plan
review approved; a resume whose current card differs re-runs the planner and the
plan review first. An unamended resume, a blocked review, a single-file story and
an amend before the first spawn behave as before. Walked with sonnet and codex
planners; a haiku planner may treat the old reviewed draft as work to do, which
the existing "the planner changed the repository" stop still catches.

## v0.23.7 — a reviewer is handed the diff's address, not its body

Every review prompt pasted the whole diff in: once for a story or free review, and
once per stage of a sprint review — three finders, up to two verifiers, the fixer
and the closer — so a sprint-sized diff could fill most of a smaller model's
context window before the reviewer read a file. A review prompt now names the
range instead: full base and head SHAs, the `git diff` command that reads it and
its per-path form, the commit list, and per-file change counts. An empty range
says so. The reviewer reads as much of the diff as its job needs; section titles
are unchanged.

## v0.23.6 — a released sprint is not a sprint waiting to close

SessionStart told a lead to run `/sprint-close` on a sprint it had already
released, at every session until a new sprint existed, because nothing recorded
that the sprint shipped. Sprint post-merge now writes a release record under the
data root naming the sprint, its merged sha and its tag, or no tag under
`versioning: off`; a dry run or a refused post-merge writes none. NEXT reads it:
a released sprint with nothing open says to run `/create-sprint`, a released
sprint with an open card names the card to schedule into a new sprint, and an
unreadable record asks for recovery. A sprint with no record behaves as before.

## v0.23.5 — a headless role finishes its work inside its turn

Issue #80. A headless run ends with its turn and kills any background task, and
Claude Code moves a foreground Bash command into the background once it outlives
its timeout, so a reviewer could exit with a staged, unverified patch and no
round. Every headless Claude role now launches with
`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` and its Bash timeouts at the role's
bound, so long commands run to completion in the foreground. Values already set
in the launching environment are kept; Codex launches are unchanged. The bound
now defaults to four hours for executors and reviewers alike, and
`XP_AGENT_TIMEOUT` still overrides it.

A background task still killed at exit is named in the run's error output. A
review refusal over a dirty tree saves the staged and unstaged work as a patch
under the data root's `reports/` before offering `git reset --hard`, and offers
no destructive recovery when it cannot save one.

## v0.23.4 — versioning can be turned off

Issue #77. `versioning: off` in `.xp/config.yml` turns off the plugin's
versioning for a project whose releases and versions belong to another process.
Sprint land and free land compute no version, so a repository whose tags follow
another scheme is no longer refused, and their PR titles name the sprint branch
or the free slug. Sprint post-merge cuts no tag, still runs the sprint-close
lifecycle and clears the recorded sprint branch; free post-merge cuts no tag and
still finishes the card. `version_files` is ignored in this mode, and any other
value of `versioning` refuses. Unset keeps today's behaviour. PROCESS.md and the
close skills no longer describe tagging, which the scripts report.

## v0.23.3 — bracketed paths are paths

Issue #81. Files declarations now preserve path segments containing parentheses,
square brackets, or braces while continuing to refuse whitespace outside a
trailing annotation, and refuse unbalanced brackets such as `test_{a,b}.py`
shorthand. A parenthesized segment is no longer silently truncated, and `x.py(note)`
without a space now declares that literal path. The refresh receipt tracks a
bracketed path literally rather than as a git glob.

When a card refresh refuses a Files declaration, its terminal now names the bad
entry and repair instead of reporting a missing receipt and asking the lead to
repeat the same failing refresh.

## v0.23.2 — a resume refusal names a route that can succeed

Issue #78. When `spawn.py resume` refused a taken-over tree, its recovery said
only "commit, then resume". A lead who committed a complete story by hand
was then refused with "the teammate made no commits of its own" and given the
same advice, so following it looped forever at the cost of a full teammate run
per lap. Both resumed refusals now name both routes: if the committed work
completes the card, run `close.py story <id> review` (or `close.py free <slug>
review`) from that worktree; if work remains, resume. The no-commits guard is
unchanged.

## v0.23.1 — absence is not a pass

Release post-merge now refuses before tagging when `version_files` is unset or
empty, and names the `.xp/config.yml` key to configure. A configured matching
manifest still cuts the tag unchanged. A project whose version does not live in
a JSON manifest sets `version_files: none` to release without that wall; the
tag line then says no manifest was checked.

The seven close actions that parsed and then dropped `--dry-run` now preserve
their branch, review artifacts, plan, sprint record, release tag, and teardown
state during previews.

Land no longer charges another review merely because trunk moved. It permits a
trustworthy forward base change when trunk and the story touched disjoint files,
while shared paths and divergent recorded bases still refuse.

## v0.23.0 — nothing breaks a consuming project in silence

Milestone 12. Five defects that a consuming project would have hit without being
told, and one that would have cost it a rule.

The SessionStart banner names the plugin's absolute path once instead of twice,
which halves the profile's cost per path character and raises the derived
constraints allowance to 4,576 bytes — a project whose `.xp/constraints.md` sits
at the shipped 4,500-character cap now has it delivered whole, where before it
lost a rule at a long checkout path.

`close.py sprint <id> milestone-done --dry-run` no longer performs the close it
previews. The flag was parsed and dropped, so a preview closed the milestone and
the real run that followed refused as already-done.

A relaunched review no longer destroys the artifacts `salvage` exists to record.
Unrecorded reports and patches are rotated aside rather than unlinked, on both
the story and sprint paths, and a round recorded out of order can neither clear
a live blocking finding nor be cleared by one that never saw it.

A `Worktree bootstrap` declaration written as a markdown heading is now refused
loudly, naming the offending line and the one-line shape that works. It used to
be skipped in silence, byte-identical to having no bootstrap at all, which left
a spawned executor in a worktree with no dependencies installed and nothing said.

`SessionStart` now warns before truncation when a project's constraints exceed
the derived budget, naming the overage and the remedy. The git-hook wall is
unchanged: a project between the two limits still commits.

## v0.22.1 — the running plugin owns its pin

After an upgraded plugin is reloaded in an existing lead session, its next Stop
hook now repoints `env.json` to the root and version of the copy actually
running. Spawned roles cannot move the lead's pin, an already-current pair is
left byte-untouched, and a failed repoint cannot disable the existing red-Verify
gate. The recovery refusal now names both truthful routes: a new lead
SessionStart or `/reload-plugins` followed by the next turn.

## v0.22.0 — the close spends what it must and keeps what it knows

The sprint close paid twice for what it already measured, and threw away what it
already knew. Six cards, all of it observable in this release's own close.

The falsifier batch stopped re-running records the ledger already calls disposed,
and a record tagged with a cheaper tier now defers when a tier that covers it is
about to run — declared by the project, pinned to the tier commands it was declared
against, so a tier edited later refuses loudly instead of silently un-covering every
record tagged with it. Before this, only the literal `full` bought the deferral, so
the honest tag was the expensive one and almost nobody used the field.

The full tier runs once per close when the tree has not moved, keyed on the staged
merge's tree rather than a commit SHA — on the pending arm the tree being measured
has no SHA at all. The release PR now carries the sprint's record: each story with
its merge SHA, the round's counts, the tier that ran and the tree it covered, and
whether that tier ran in this leg or reused a receipt.

`recover` describes the sprint the state root records as OPEN rather than the
highest-numbered heading, falling back loudly. A spawned session no longer repoints
the lead's pinned plugin root, and a lead's refresh is reported rather than silent.

Also fixed: a work.md record's `Files:` line is parsed by the same rule as a card's;
the sprint marker survives a concurrent write landing during a long tier; and a
plugin-root move notice is bounded so it cannot evict a constraint from the profile.

## v0.21.5 — every plan.md writer takes the lock

`work.edit_plan()` does read-modify-write inside an exclusive flock, and
`flip_card` says why: a sibling lane may be flipping its own card right now. But
only two callers used it. `slate_review.py` restored a card with a bare
read-then-write, and the card-refresher subagent edits the plan by shell, detached
for minutes, with nothing about the lock in its charter.

"Different cards cannot collide" holds only among `edit_plan` callers. An unlocked
writer rewrites the whole file from whatever it read, so a `ready` that flipped one
card under the lock was erased by a refresher that had read a different card
minutes earlier — no error on either side, and the ready marker left disagreeing
with the plan.

Reported from a consuming project (#69), which also narrowed it correctly: `ready`
and `land` interleave fine, so the lock was not widened. Only the unlocked writers
changed.

This is the code cause of a rule this project had been paying in prose — "never
write plan.md while a refresh is running" — which constraint 5 says belongs in the
code rather than in a lead's memory.

One guard changed direction alongside it: a refresh that also moves text outside
its own card no longer refuses. Under the candidate handoff that motion cannot be
told apart from a sibling lane's own locked flip, and refusing it would red the
parallel case this release exists to make safe. It is reported on the receipt and
in the handoff line instead, and `ready` proceeds.

## v0.21.4 — a declared path is never silently un-declared

`declared_files()` split the `Files:` block on commas before normalising each
entry, so a parenthetical annotation containing a comma was split across it and
the real path it annotated never entered the declared set — replaced by two
fragments that match nothing.

It mattered because writer and reader shared the break: the card-refresh receipt
was built from `declared_files()` and checked with the same call, so the check
compared a broken set against itself and could never refuse over a dropped path.
The fragments stored as null and compared equal forever, so a receipt read fuller
than its real coverage. Field-reported (#68) with a card whose central deliverable
was exactly the swallowed files, reported fully checked and never hashed.

The mirror of #45 in the same function: that was a loud false refusal, this a
silent false clearance. Fixed on both sides — an entry that does not resolve to a
plausible path is now reported rather than dropped, and `templates/plan.md` states
the contract it never stated, which is what invited the annotation.

## v0.21.3 — a failed merge says which failure, and the refusal survives it

- **A merge that fails no longer crashes instead of refusing.** Both checkouts in
  `close.py story <id> land`'s local merge path ran under the default `check=True`.
  The recovery one exited 128 whenever a story worktree still held the branch — the
  normal arrangement at land time — so the refusal it was about to print never ran
  and the operator got a `CalledProcessError` naming a checkout instead. The forward
  one is reached only when no separate worktree holds trunk — what a consuming project
  without one always has — and it crashed the same way whenever that checkout itself
  failed, which is how the reported stale lock surfaced there. Neither is attempted
  where a worktree already holds the branch, and a checkout that does fail is now
  reported.
- **A merge failure says which failure it was.** The refusal asserted "merge
  conflict: resolve on the story branch" for every cause, and git's stderr was
  captured and dropped. The reported case was a stale `.git/index.lock` from an
  interrupted land — `fatal: Unable to write index.` — sent to conflict resolution,
  the one remedy that could not fix it. Unmerged paths are now probed before the
  abort clears them; a real conflict keeps its guidance and everything else carries
  git's own reason plus the next action — nothing merged, so clearing the cause and
  re-running land owes no re-review (GitHub #65).

## v0.21.2 — a verdict the harness cannot read is not a rejected plan

- **A plan review is no longer lost to how its verdict was written.** A disposition
  written as a bare JSON object inside prose was found by the parser's own scan and
  then refused anyway — the scan collected it and never used it — with the same
  message as a file carrying no verdict at all. The charter now names one
  unambiguous format, the parser accepts what the charter instructs, and a verdict
  returned by the reviewer but absent from the file is still consumed.
- **A verdict the harness could not read is distinguished from a plan the reviewer
  rejected.** `replan` treated both as "blocked", so `spawn.py resume` discarded a
  clean plan and re-ran planner and reviewer into the same wall — a gate that fails
  closed but is unreachable by retry, at two agent rounds per attempt (GitHub #62).

## v0.21.1 — a passing plan review stops blocking itself over markdown

- **Plan-review reasons are compared by words, not by punctuation.** A reviewer that
  wrote a reason as ordinary markdown in the plan and as plain text in its JSON
  disposition had the whole round discarded (GitHub #60, the sibling of bug
  6677e018 which fixed the blockquote marker the same way). Enumerating markers one
  at a time fixed the blockquote and left the backtick; the comparison now ignores
  presentation as a class, while a reason genuinely absent from the plan — or
  present with different words — still refuses.

## v0.21.0 — what we ship says what it does

Five changes close gaps between what a shipped surface claims and what it does.

- **Every git path runs a secrets wall that can red.** A no-ff merge now hits a
  scaffolded `pre-merge-commit` on both hook variants, and the push arm proves its
  scan range resolves before trusting it — gitleaks exits 0 on a range git cannot
  resolve, so an unfetched remote sha previously published unscanned. The push
  refusal names the remediation that actually works: rewriting outgoing history,
  not a later removal commit. The lefthook push arm is documented as best-effort
  and its skip is pinned by a test, because lefthook's hook sync erases any patch
  we apply to the generated hook.
- **A review refuses without the rubric that defines its judgment.** Story and
  sprint review bundles no longer hand an agent `(missing: JUDGMENT.md)`; missing,
  empty, unreadable and non-UTF-8 are four named states, each with its next action.
- **Free work starts from trunk without moving the lead off it.** `free start`
  leaves the lead on trunk, names where release artifacts get cut, and the review
  path can no longer mint its own credential for work that was never spawned.
- **The teammate profile target is a project's own number.** `profile_target` is
  declared in `.xp/config.yml` (default 806) as a story-card allowance measured
  against each project's floor, replacing a fixed 4,500 that gave different
  projects a 50% different card budget. The note names the plugin's own share when
  the plugin is the largest contributor.
- **The process document names what a lead does mid-sprint.** Record, keep work on
  the sprint branch with `[sprint-direct]`, or cut a patch tag off trunk to ship now.

## v0.20.0 — release evidence stays complete and actionable

Six changes keep release decisions bound to the evidence that actually earned
them.

- **Later review rounds retain every prior finding.** Presentation remains
  bounded in human-facing merge summaries, which point to the exact durable
  round artifact holding the complete result.
- **The full gate can clear only an explicitly bound deterministic blocker.**
  Sprint closers may bind their own blocker to the existing full tier, but code,
  gate or trunk motion and every ordinary judgment blocker still require review.
- **Every review round owns a numbered artifact.** Markers name that artifact;
  missing or corrupt bindings refuse instead of guessing an older report, and
  legacy round-one files migrate without first-gap reuse.
- **Every launched role uses the configuration seat it names.** Planner, slate
  reviewer and card refresher now have explicit routes while older configs keep
  their documented fallbacks.
- **A red falsifier batch preserves the whole diagnosis.** Close reports every
  red command with bounded stdout and stderr and can file one combined bug with
  the stable union of its source Files declarations.
- **Cap-triggered extraction is standing authority.** It needs no separate
  approval; the before/after collection count and green baseline are the
  behavior-preservation wall.

## v0.19.0 — the loop gets cheaper to run and recover

Five changes remove recurring work without weakening the independent feedback
that catches real defects.

- **Component and density caps are guidance, not gates.** The ratchet still
  reports every component, refuses empty measurements, and enforces the hard
  500-line file cap. Shipped Python remains 88.0% smaller than the predecessor.
- **Handoffs carry durable artifact references.** Successors receive paths and
  record ids instead of inlined plans, reviews, and logs; state and rationale
  remain in the prompt.
- **Every story stage has its own transcript name.** Planner, execution-plan
  reviewer, executor, and diff reviewer logs no longer overwrite one another.
- **Salvage protects evidence before diagnosing repository dirt.** Story and
  sprint recovery distinguish absent, unreadable, moved, and dirty states and
  name role-specific repairs without destructive reset advice.
- **Planner and executor receive separate briefs.** The planner gets a resolved
  read-only charter; the executor gets a declarative root brief. The redundant
  close prohibition and manual plan-review affordance are gone.

At close, the falsifier batch caught and fixed one shipped numeric constraint
citation that resolved to no rule in a freshly scaffolded consumer.

## v0.18.1 — the ceilings got a floor, and the prose got its second halves back

A ten-way audit — five skills, five always-on injectibles, each auditor given the
artifact's goal from OUTSIDE it — found ONE defect nine times: the second half of
something squeezed out. Not vagueness, amputation. `free-close` said "your release
artifacts are yours" and never named `post-merge`, which is what tags. Every capped
prose artifact measured 96-100% of its ceiling, and the cheapest words to cut are
the ones supplying a referent, so nine independent squeezes reached for the same
kind of word.

- **Every prose cap carries a floor** — `cap >= live/0.9`, re-cut when a fix lands,
  and the five skill caps are now enumerated from the skills directory rather than
  hand-listed. `xp-setup` joins them: the one skill with no cap was also the only
  one whose defect was a stale claim rather than an amputation.
- **`free-close` names `post-merge`** — `land` opens the PR; `post-merge` tags. A
  lead following the old text shipped an unmerged PR and no tag at all.
- **The loop map names the free lane's entry and its spawn**, and says
  `Background every long leg; no timeout` — a lead who read the old map went from
  `start` straight to `review` and built in their own checkout.
- **`JUDGMENT`'s Bar is a condition on the deviation**, not a second competing rule;
  **`VALUES`' Courage** says fix OR record, now.
- **Five general rules seeded into `templates/constraints.md`**, phrased to carry no
  trace of this repo, with a guard that reds if one does.
- **The byte-profile guard measures its claim, not the machine** — it constructed
  nothing and read whatever path the checkout happened to sit at, so it passed for
  a lead at 59 characters and silently forbade every spawned teammate at 102 from
  committing anything at all.

## v0.18.0 — the default path finishes a multi-file card

Milestone 8's spine. `spawn` runs a story as four staged roles that each do one
thing and exit — planner, execution plan review, executor, diff review — so no
agent waits on a detached child across a turn boundary, which is how the field
report lost 2 of 3 multi-file stories on 0.16.0.

WALKED, not asserted: a real multi-file card, on the scaffold-default
`claude/sonnet/medium`, through all four stages against a live harness
(`walks/story-102-four-stages.md`). Every stage started, completed and exited.
The fourth stage earned its place immediately — it caught the executor shipping
a feature with ZERO executing tests, proven by mutation rather than by reading:
neutering the guard left the card's own Verify reporting the same count the
commit cited.

- **Four artifacts, four names** — every review is now named for what it reads:
  slate review → card refresh → execution plan review → diff review. The sprint
  step's old name, `card review`, moved rather than rotated, so no record filed
  before this release silently inverts.
- **Card refresh** rewrites one card's stale existing-code claims against HEAD
  before `ready` mints its digest, and `ready` REFUSES until it has run. A receipt
  binds it to HEAD and to each declared path's committed state.
- **A blocked plan review can be resumed out of.** It records `blocked` rather
  than nothing, so a resume replans instead of re-reviewing the same draft
  forever — "blocked" and "never ran" no longer spell the same.
- **Land discloses every round's reviewer work**, not just the last. A second
  round used to overwrite the first's coverage, so a lead assented to a merge
  that hid what the first reviewer had changed.
- **An unset test tier is answered identically in both legs** — the git hook and
  the close leg now give the same refusal, discharging a debt filed 2026-08-25
  that asked planning to pick one deliberately.
- **The commit gate got its time back**: the fast tier is partitioned by measured
  duration rather than by hand, taking pre-commit from ~166s to ~58s.

## v0.17.0 — the process runs itself, or it is not a process

Milestone 7 closes. Card review now reaches a lead on **either harness**: a Codex
lead with no `--plugin-dir` and no subagents reaches a real card review through a
headless runner, walked live on codex-cli 0.150.1 — its retries joined the running
reviewer rather than launching a second one, and that review returned RED on the
story that created it.

- **`/create-sprint` and `/free-close`** — the last two loop steps with no shipped
  page now have one, and every command a skill names is walked against the CLI
  rather than pinned as a substring.
- **SessionStart names the next action**, not just state: one deterministic `NEXT:`
  line from card status and worktree state, with every unenumerated state refusing
  to guess rather than inventing a step.
- **A killed review's artifacts outlive the process that wrote it** (issues #41,
  #44): `sprint salvage`, a land refusal that distinguishes "Verify redded on the
  reviewed tree" from "no review ran", and reports that survive the kill.
- **The `.xp/` scope guard reads a `Files:` line as prose** (issue #45): backticks
  and a trailing `(new)` no longer make it refuse a path the card names, and its
  refusal names the patch that survives instead of implying the work is lost.
- **A mandatory step that fails twice escalates** rather than being skipped.

Fixed at close, each caught by the falsifier batch or the sprint review rather than
by a story: the commit gate's ceiling re-cut for a suite grown to 1,129 tests, a
falsifier naming a test another story had moved, two comments citing a constraint
index meaningless outside this repo, and a card-review marker whose writer and
reader disagreed on zero padding — which made an incomplete review indistinguishable
from a completed one, a skill-command walk that covered `/create-sprint` alone while
the other four skills' spellings stayed pinned as substrings, and the seam between
the recovery this release ships and the route a lead is sent down to reach it —
review deletes the round's artifacts before it spawns, on BOTH nouns, so issue
#44's own suggested recovery destroys what `salvage` would have recorded. It now
says what it is about to delete, and names salvage, before it deletes it.

## v0.16.0 — the loop names the thing that carries each step

Sprint 15, opening Milestone 7. v0.15.0 shipped and leads did not follow the process
unless a human named each step; the cause was in the artifacts, not in anyone's
attention. Five cards make the loop self-routing.

- **`JUDGMENT.md` is new, and every injection carries it.** The comment rubric, the
  finding bar, the record shapes, the polarity contract and the red/hooks rules were
  duplicated between `PROCESS.md` and `TEAMMATE.md` and reached the reviewers through
  neither. They now live in one shipped document that all five injection sites carry,
  and `PROCESS.md` more than halves — 2,826 characters to 1,274. The teammate profile
  cap moves 1,200 → 1,365 to fund it, with the measurement and its funding in the
  commit that took it.
- **Every loop step names the command or skill that performs it.** `PROCESS.md`'s five
  steps named no skill at any step and never named `spawn.py <story-id>` at all; the
  skills appeared once, in a sentence *about* them. Each step now routes: `/xp-setup`,
  `spawn.py ready`, `plan_review.py`, `spawn.py <story-id>`, `/story-close`,
  `/sprint-close`, `close.py free`.
- **The guard that checks that routing now acts on real surfaces.** It enumerates the
  shipped skills directory rather than a hand-list, scopes routing to numbered steps or
  to stdout captured from a real leg run, and walks the named commands with `--help`
  instead of matching a hardcoded table that would survive a rename. The no-`.xp/`
  refusal routes to `/xp-setup` rather than to version control — a refusal is a naming
  site.
- **A leg that finishes names the next step, and the step is the skill.** The story
  handback said `close.py story <id> review`, which is `/story-close`'s step 2 — past
  the preflight, the fix-or-ask judgment point and the digest replacement. It now names
  `/story-close`. Verified live on codex-cli 0.150.1, which resolves the token and reads
  the shipped `SKILL.md`. The free leg is deliberately unchanged until `/free-close`
  exists.
- **Sprint cards get a reader who did not write them.** `card-reviewer.md` is a new
  shipped charter, routed from `/sprint-close`, that reads a proposed slate without the
  lead's conclusions and checks slate ordering and funding, AC-to-Verify mapping,
  existing-code premises by executing them, and pins the cards do not name. Its checks
  are written from two measured data sets: this project's own hand-run over the Sprint
  15 slate, and a parallel run on an unrelated project.

Also: this repo's own `lefthook.yml` now reads its test tiers from `.xp/config.yml`
through `run_tier` instead of restating them, which is what the shipped template already
did; the twenty-second component re-cut moves three lines to `close`, total unmoved at
5,570; and `sprint-close/SKILL.md` stops promising a confirming round for lead changes
that `close.py` actually exempts.

## v0.15.0 — each harness can trust what the other is running

Sprint 14, opening and completing Milestone 6. Six cards make installation state,
role readiness, free work and Verify paths explicit across both supported harnesses.
The sprint spends fourteen net shipped lines, raises no total cap, and funds its one
component re-cut from the removal of `--in-place`.

- SessionStart compares the running plugin with the other harness's installed record
  and reports version drift with the install command that repairs it at the scope the
  stale record holds — never `marketplace upgrade`, which exits 0 on a local source
  without touching it. Plugin identity comes from the manifest; records are scoped per
  install; a long-running session is never compared with its own newly updated record;
  and no repository-local path leaks into a consumer install. Absent harness, absent
  plugin, stale plugin and changed installed version remain distinct states, and a
  record whose identity, version or scope is not a plain token reads as unreadable.
- Role preflight now proves the selected harness has this plugin before launching the
  first reviewer, including dry runs. A missing install refuses before any finder,
  verifier or fixer spend, while disabled roles retain their own refusal.
- `xp-setup` offers the normal marketplace install for each configured harness. The
  published Codex path was installed and walked as a consumer would run it.
- `spawn.py --in-place` is gone. The process no longer offers the lead a route to act
  as its own executor; code is written on a branch in a teammate worktree. Ordinary
  story spawn and carded free work retain their handoff and landing paths.
- Every free patch now has a card: mint, amend, drift detection, Review, Verify,
  salvage and the distinct free landing command all use the same lifecycle. The old
  cardless branch is removed, and handoffs name the slugged free id they can land.
- Verify documentation now states that argv runs without a shell from the repository
  root. Subprojects use their runner's working-directory option; the README's `uv
  run --directory` example was walked passing, failing and with the directory option
  removed.
- The fast-tier cost falsifier uses a same-run load control, so host contention does
  not impersonate a suite regression. Fault injection proves suite-only slowdown still
  reds, and timer-dependent watchdog tests remain in the full release tier.

## v0.14.1 — the free leg names its own land command

Patch. One field-reported defect from the only consuming project running this plugin,
and one of its class found beside it at review.

- After a reviewer patch, a FREE card's handoff printed `close.py story <branch-key>
  land` — the story leg's subcommand and the branch-style id, where the free leg takes
  `close.py free <slug> land`. A reader who followed the printed line got a refusal.
  `close.py` built the noun as `story {story_id}` with no arm for the third leg, and
  `free.cmd_review` knew the slug but dropped it where `cmd_land` already threads it
  through. The noun now travels in the launch marker, so `salvage` is fixed by the same
  change and markers written by older versions still record.
- Both free handoffs echo the slug SLUGIFIED. `free start` accepts `Fix Typo`, and only
  the spelling its branch carries survives argparse.

## v0.14.0 — every mechanism has a reader, or it goes

Sprint 13, opening Milestone 5. Six cards. Three remove shipped code; the other three
add an amend verb, a fenced-disposition parser, and the archived-record exclusion that
stops a forged record. The plugin ends the sprint measurably smaller with nothing
lost, and no size cap was raised or re-cut.

- A plan review whose disposition is FENCED in a ```json block is now accepted
  instead of discarded (github issue #38). The findings were written to disk and
  then thrown away, the plan left edited, the round lost, and the wrapper exited 2
  saying no disposition was written — twice costing a full story cycle on one card.
  A report carrying ordinary markdown brackets beside its verdict is accepted too.
  Two decodable JSON OBJECTS still refuse rather than guess which one is the
  verdict, and prose carrying no object at all still refuses exactly as before.
- A [ready] card can be amended honestly: `spawn.py amend <id> --reason '<why>'`
  re-mints the credential, records the reason and the prior text beside it, and
  LEAVES the status unchanged. `spawn.py ready` now refuses to re-mint a card that
  has already been handed to an executor — including one launched with `--in-place`
  — which closes the undocumented two-flip path that re-minted a digest with no
  record of what changed. Free-lane cards keep that path for now.
- An ARCHIVED record's falsifier no longer runs in the sprint-close batch, in either
  the live block form or the compacted stub, and archive now wins over resolution
  when a record carries both. Three archived debts were executing every close and a
  red one would have appended a forged bug claiming the latent problem materialised.
  The cost, recorded deliberately: archiving is now an unchecked done-marker, so "a
  dropped debt that matters will red again" holds only where a test tier covers it.
- The merge-delta FILE STORE and its sprint-review bundle section are gone: they had
  no reader and never fired. The land-time stdout print, which the lead does read,
  and the narrowing that spares a clean sprint-branch overlap a second review round
  both stay.
- The shipped plugin no longer names any test runner. `pytest`, `py.test`, `-k`
  selector syntax and node-id spelling left `work.py`; the rule they enforced is this
  repository's own and its check now lives in this repository's pre-push hook.
- Also removed for want of a reader: the legacy `verdicts[]` recovery arm, the
  session `.alive` touchfile writer, the stale in-repo plan detector and its
  migration command, the stream runner's output-injection parameters, the plan-review
  marker's unread `plan` field, and two argv re-exports. `debt_budget` stays — it has
  a reader in PROCESS.md and was nearly deleted on a premise that measured false.
- The teammate profile target moved 2500 -> 4500. At 2500 it could never be met by
  any spawn — the project's own capped files are ~3240 tokens before a card line — so
  it fired every time and advised retiring a file a constraint pins.

## v0.13.0 — a leg that already ran is not re-bought

Sprint 12. Three cards, one property: no leg in the pipeline pays sweep price for a
confirmation. This closes Milestone 4's last open exit clause.

- A free patch release now pays `tests.story` rather than `tests.full`. `tests.full`
  remains the sprint release boundary alone. A project that configures only `full`
  and no `story` now runs no tier at a free release — loud (one stderr line), and the
  say-so-don't-refuse policy is unchanged, but the leg that hits it is now a release.
- On a sprint integration branch, a clean non-gate overlap with the branch is NAMED to
  the lead at land and written as a story-scoped path list that every sprint-review
  stage reads, instead of buying a second story review round. Gate-file overlap still
  refuses, because it changes what land runs; conflicts still refuse at the trial
  merge; and free and story releases still refuse any overlap, because neither has a
  later sprint review to inherit the signal.
- Records may declare `--covered-by TIER`. When that tier RAN and PASSED in the same
  close, the batch takes its verdict and names the record it trusted instead of
  re-executing the falsifier; when the tier was not run, red, or no longer configured,
  the falsifier runs as before. The author asserts the coverage and nothing checks it —
  `PROCESS.md` says so in those words. Records filed before this version have no
  declaration and execute exactly as they did.
- `config_block_value` no longer silently drops tab-indented keys, which would have
  made an unresolvable tier indistinguishable from an unconfigured one.

## v0.12.0 — projects act, milestones move

Sprint 11. Two stories held out of v0.11.0 until their product contracts were clear.

- Projects can configure one shell-free `lifecycle_command`. It receives
  `sprint-open`, `story-close` or `sprint-close` plus the id and runs before the
  corresponding branch, merge or tag transition. A red command refuses; retries may
  invoke it again, so idempotency and best-effort policy remain project-owned.
- Opening the first scheduled sprint under a planned milestone atomically writes
  `[in-progress]`. Sprint close proposes an explicit `milestone-done` action only
  when every card under the milestone's Sprint sections is done or retired;
  explicitly unscheduled pools do not block it.
- `milestone-done` rechecks scheduled-card terminality, executes the milestone's
  one-line `Done when:` through the shared argv grammar without a shell, and only then
  writes `[done]`. Missing, prose, shell-bearing, non-runnable or red conditions
  refuse without changing the plan.
- Verify now rejects `cd` even on systems that expose `/usr/bin/cd`, preventing tests
  from silently running in the wrong directory. Lifecycle commands also reject
  chains instead of executing only their first argv command.

## v0.11.0 — commands are argv, handbacks are states

Sprint 10. Two stories, plus release-gate repairs found by the durable falsifier
ledger.

- `Verify:` is parsed once as one or more argv commands separated by unquoted `&&`
  and executed sequentially without a shell. Quoted arguments and chains remain;
  expansion, redirection, pipes, backgrounding, substitution and prose are refused at
  ready/review/land before any command runs. Existing cards that relied on shell
  syntax must move that logic into a script and name the script in `Verify:`.
- Executor handbacks now record explicit NEVER SPAWNED, RUNNING, STOPPED and FINISHED
  states. A clean completed story can be resumed by a fresh executor without deleting
  its worktree or branch; launch invalidates an old FINISHED credential by writing
  RUNNING, and a dirty FINISHED tree refuses. Handoff markers created before v0.11.0
  have no `state` and are refused until the lead discards/re-spawns or records a real
  STOPPED recovery—never forge FINISHED.
- This repository's subprocess-heavy fast tier caps xdist at eight workers. On the
  16-core dogfood box, `-n auto` took 135–253s; eight workers ran 934 tests in
  92–110s without weakening the existing 120s/150ms guards.
- Shipped source comments no longer cite project-local constraint numbers. A fresh
  consumer has its own constraint list, so the same index can name a different rule
  or nothing at all.

## v0.10.1 — what a consuming project hits on upgrade

Free patch. Both defects are consumer-facing and v0.10.0 shipped the first one.

- `constraints_size` refused an upgrading project on every commit and named no next
  action: v0.10.0 made `constraints_chars_cap` required, ships it only in the scaffold
  template, and setup never overwrites an existing config. The refusal now names the
  exact line to add. The policy is unchanged — an absent cap still refuses, as an
  unset test tier already does one function down — because defaulting it would impose
  a ceiling the project never chose and treating it as "no cap" would disable, on
  upgrade, the only enforcement that constraints still reach the lead.
- A `Verify:` line carrying backticks or `$(...)` is refused before ready, review and
  land instead of reaching `/bin/sh` as command substitution. Accepted lines keep the
  shell grammar every card relies on, `&&` chains included. This is the substitution
  half of GitHub #14 only: that report's `&&`-chain symptoms are still undiagnosed and
  the issue stays open.

## v0.10.0 — the profile fits the transport, and the sprint branch is per clone

Sprint 9. Five stories, two of them scheduled mid-sprint: one to unblock the close,
one on a bug that surfaced trying to run two sprints at once.

- A confirming sprint round is one story-shaped reviewer over the delta that can FIX
  inside its own round, not a scoped fanout that could only find. `named_paths` is
  deleted; round 1 keeps its four stages.
- The Sprint-8 Codex-lead walk is written down (`docs/AUDIT.md` §10), read from the
  recorded session rather than re-driven. It found that Codex truncates SessionStart
  hook output at 10,000 BYTES — head 4,916 + tail 5,084, identical across six samples
  — with no notice of its own and the middle removed.
- The lead profile is measured and capped in BYTES and now delivers every constraint.
  The digest, recovery block and sprint slice left the profile; `session_start.py
  recover` prints them on a tool channel with its own budget, and PROCESS.md's head
  names it. `constraints_chars_cap` is enforced by the scaffolded git wall.
- Each sprint-review stage resolves its own role (`finder`, `verifier`, `fixer`,
  `closer`), falling back to `reviewer` so a config predating the keys still runs.
- The sprint branch is recorded per clone in the state root, not in tracked config, so
  two clones can run two sprints; a stale tracked key refuses instead of retargeting
  a merge to trunk.

## v0.9.0 — completed work is kept, and the pipeline can close itself

Sprint 8. Four deliberately disjoint stories opened Milestone 4 by preserving work
that a completed leg had already paid for.

- Plan review now stops at its finding bar: addressable findings edit the executor's
  plan, while loud findings remain visible without forcing invented edits or another
  round. Sprint-slate and capacity judgment stay with the lead's card review.
- A sprint-review stage that refuses no longer erases the reports earlier stages
  wrote. The round records that it is incomplete, which stages actually reported,
  and the findings that survive; land refuses that truthful state.
- Pytest falsifiers using `-k` are rejected at filing. Live records were migrated to
  exact node IDs, so renames fail loudly instead of certifying an unrelated test.
- A spawned story can run the plugin copy in its future worktree, including resume
  and free-branch paths. Consuming projects without plugin sources keep the installed
  copy, and the handback tells the lead which root and version every close leg uses.
- Codex now receives this repository's conventions through `AGENTS.md`, which points
  to the shared `CLAUDE.md` rather than duplicating it.
- Sprint close now treats a retired card as terminal. The old done-only check called
  folded work unfinished and stopped this release; an exact regression test holds
  both the retired and active-state arms.

## v0.8.2 — a carded free patch lands where the free legs look for it

- A free patch WITH a card is now spawned onto the branch `free start` cut. Spawn
  derived its own name from the card title and branched from the integration
  target, so the executor's work landed where the free legs refuse it — and the
  lead's own commits on the free branch were absent from it, which made `reset`
  the obvious recovery and a silent way to lose them.
- The branch rule lives in `story_branch`, the one function both spawn and resume
  call, so a stopped free patch still resumes into its own worktree.
- Spawn now reports where that branch went: it says the tree CONTINUES the free
  branch rather than claiming it was cut off the integration target, it names the
  free review leg and the worktree to run it from — the story leg accepts a free
  id and writes the same marker free land reads — and if the lead is standing
  somewhere else, the refusal asks for `git checkout <branch>` instead of leaving
  `git branch -D` as the obvious way past it.

Bug 3dc03ed1 — a review losing its round to a file the lead left before it
started — is NOT fixed here. The attempted narrowing was inert: `close._preflight`
refuses a dirty tree before the reviewer launches, so the baseline is always empty
and the comparison collapses to the old check. Folded into story-054, where
recording the round from the artifacts already on disk is the shape that works.
Its plan-review twin needed no change: that leg compares the tree before and
after, so a file the lead left BEFORE it starts already costs no round, while one
left DURING it still refuses. Constructed both directions to check.

## v0.8.1 — three checks that could not red, and a record that stops growing

- Shipped comments no longer cite constraints by INDEX. Indices are project-local:
  `xp-setup` seeds a starter list and every project grows its own, so our
  "constraint 10" landed in a tree where 10 governs something else entirely.
- A plan review that produced findings is no longer reported as one nobody signed.
  Absent, unreadable and unsigned are three states; the notice enumerated two, and
  a consuming project lost a complete review to it.
- Report list caps now bound the DISPLAY, not the data. Past the cap, findings
  reached no verifier and the "(+N more)" placeholder was judged as if it were one.
- `work.py compact` moves disposed records' prose to `archive.md`, keeping their id,
  disposition and falsifier in `work.md`. The sprint-close corpus is unchanged —
  same falsifiers, same commands — and the archive is written and verified before
  `work.md` is touched. Measured on this repo: 528KB to 350KB.

## v0.8.0 — the harness cannot silently fail to do the work

Sprint 7. Milestone 3 closed: a consuming project ran a full sprint under released
versions and reported it (AUDIT.md §9), hand-steps named as the deliverable.

- A story-close round is refused unless the pipeline ran the card's Verify ITSELF,
  on the tree the round would certify. `blocking: []` used to be the reviewer's own
  word that Verify ran; a field report measured four rounds green with the build dead.
- The reviewer's bound is SILENCE, not a wall clock. A productive reviewer was
  killed twelve minutes after its last commit and the lead was told nothing happened.
  The refusal now names the live log, the salvage route, and `XP_AGENT_TIMEOUT`.
- A killed reviewer's round can be salvaged instead of re-bought.
- A confirming sprint round reads only its delta and re-runs only the finders whose
  paths moved, and the record says it was scoped rather than swept.
- Every leg that FINISHES names the next step, the way a refusing leg already did.
- Codex can spawn codex: DESIGN's "cannot on macOS" was measured against the wrong
  variable and is retired. Codex now runs as executor, nested plan reviewer, and
  story reviewer.
- Test fixtures copy a finished repository instead of rebuilding it: 16.97x on
  fixture cost, ~14% off the tier with six more tests.
- Constraint 12 now says prose that instructs an agent to run something is itself a
  path you must execute before shipping it.

## v0.7.7 — the fixer validates its own patch against the wall

- Both reviewer charters now tell the fixer to EDIT, STAGE, run the repo's commit
  gate over the INDEX, fix what it reports, then diff-and-restore. It still leaves
  the tree unchanged and still never commits, so the motion guard is untouched —
  but a patch that the gate would reject is now caught by the agent that wrote it.
  Staging is the load-bearing word: a commit gate reads the index, so over
  unstaged edits it checks nothing and greens.
- When the gate refuses anyway, the refusal names the gate, quotes the cause with
  ANSI stripped, says how much of the transcript it cut, and names the patch file
  that outlives the undo offered under it — instead of a colour-framed hook
  transcript with the reason twelve lines up.
- Field-reported by a consuming project: a formatter disagreeing about array
  wrapping discarded a whole sprint-review round, closer included.

## v0.7.6 — card review and plan review are two things with two owners

- The lead's review of the sprint slate is the **card review**; `spawn.py ready`
  is the lead's per-card commitment, not a review. The executor's review of its
  own implementation plan keeps the name **plan review**.
- PROCESS.md, TEAMMATE.md and CLAUDE.md now say the lead never writes an
  implementation plan. One word had covered both artifacts, and the lead read it
  as his — measured twice in one week.
- No script, CLI verb or gate changed. `plan_review.py` still serves both.
- AUDIT.md §9 records the field walk: a consuming project ran a full sprint under
  released versions, closing Milestone 3.

## v0.7.5 — one batch verdict, and no silent internal entry points

- Sprint close runs each distinct falsifier once and maps a red verdict back to
  every record that cites it, including the bug Claim it appends.
- Internal shebang-bearing modules refuse direct execution explicitly; the
  sprint-close refusal names `close.py sprint <id> <action>` as its public route.

## v0.7.4 — a leg that stops says so, and one that finishes finishes

- All three hooks share one advisory runner: malformed payloads and crashes remain
  exit-zero but print their traceback, and the terminal-input guard lives once.
- Free post-merge finds a spawned card by its keyed worktree, removes that tree
  and its recorded branch, then independently discharges the free branch.
- The Python cap rises once to 5,500 after the measured audit; exact component
  equality enforces the attributed 1,495/2,245/585/1,175 allocation.

## v0.7.3 — completed work reports itself completed

- Plan review accepts reasons preserved across hard wrapping while still
  refusing reasons absent under whitespace normalization.
- Free post-merge now uses story land's shared worktree teardown and branch
  discharge, reporting teardown failures after continuing cleanup.
- Hooks invoked from a terminal identify their JSON-on-stdin contract and exit
  instead of blocking; piped hook behavior is unchanged.
- `free start` reports whether its optional card already exists in the plan.

## v0.7.2 — the opt-out arrives before the default does

- **Codex sandbox posture is project-selectable.** `codex_sandbox` accepts
  `workspace-write` or `danger-full-access`; the latter remains the default, so
  an existing project gets byte-identical launch argv. Every Codex executor and
  reviewer reports the posture read back from its launched argv. Unknown values
  refuse before a worktree is cut, and `read-only` is refused separately because
  the plugin's roles must write their deliverables. Claude launches are unchanged.
- **Free work uses the same spawned-executor shape as stories.** PROCESS now
  names the path; `free start` refuses slugs whose 20-character truncation would
  detach an optional card, and its nudge places project-owned release artifacts
  before review without prescribing what those artifacts are.
- **A stopped story is taken over, not started again.** `spawn.py resume <id>`
  hands a stopped story's OWN worktree — its commits and its uncommitted work —
  to a fresh teammate, which is told plainly what it inherited and that it is not
  its own. Plain `spawn` still refuses a story that already has a worktree, so
  resume is an explicit verb and never a silent reuse. Before this, a stopped
  story could only be finished by hand or discarded along with its tree.
- The Python sub-budgets were re-cut twice, still totaling 5,000 lines: once to
  fund the close/free surface, then 70 lines misc-to-spawn for the resume work.
  Both were priced against measured occupancy.

## v0.7.1 — the sandbox we never chose, and the rules that never arrived

A patch, not a sprint. Three unrelated defects that each cost a consuming
project on day one, plus one the fix for the second uncovered.

- **Codex teammates and reviewers run unsandboxed.** Every codex leg now
  launches `--sandbox danger-full-access`, and every launch PRINTS the posture,
  read back off the argv actually used. Measured on 0.149.0 with controls:
  under `workspace-write` the Docker socket, loopback TCP and a nested
  `codex exec` are each denied, and one string lifts all three — `--add-dir`
  does not, it grants path writes, not socket-connect capability. This removes
  an inconsistency rather than adding a risk class: the Claude legs already run
  with no OS sandbox, because Claude Code exposes none. **Not yet configurable
  — story-040 owes the opt-out, and until it lands a project cannot decline.**
  Gone with it: the role-keyed `network` argument, which is how the REVIEWER leg
  came to run with no network at all — true, unprinted, and believed backwards.
- **The session digest is REPLACED, and something measures it.** Its size was
  stated in three places and its lifecycle in none, so ours grew to 380 lines
  and 26,797 chars over six sprints and silently evicted four constraints from
  the lead's profile. SessionStart now refuses over the bound, naming the path,
  the count and the bound.
- **The lead profile fits, and VALUES leads it.** `OUTPUT_CAP` 12,000 → 18,000,
  derived rather than aspirational. Order is now contract: VALUES first,
  PROCESS second, neither dropped nor moved. When the cap does bind, the notice
  names every rule it dropped — computed against `constraints.md`, never by
  scanning the cut region, because PROCESS.md carries four lines of the shape a
  constraint has.
- **README says how to launch a Codex lead.** A spawn happens inside the lead's
  own sandbox, so a confined Codex lead can nest neither `codex exec` nor the
  network a nested `claude -p` needs. The flag, and what a Codex lead gives up.
- The push wall re-runs lint and gitleaks, closing the `core.hooksPath` bypass;
  an unreadable session digest costs the digest, not the whole recovery block.

## v0.7.0 — the consumer's copy: what a project that is not us can see

Seven stories. The theme is everything a consuming project hits that we never
do, because we are the only user and our tests build their own fixtures.

- **A worktree's environment is torn down, not just unlinked.** `Worktree
  bootstrap:` has shipped since v0.6.2; teardown was a promise with no code, so a
  project whose bootstrap starts a container outside the checkout was handed an
  obligation nothing discharged. Teardown now runs inside the doomed checkout
  before removal, REPORTS and continues rather than refusing (a refusing teardown
  wedges every close), and gets a wall clock — `teardown_timeout:` in
  `config.yml`, so a project doing heavy lifting raises it rather than forking.
- **An aging config says so.** A `config.yml` scaffolded by an older `xp-setup`
  never gains keys the template adds later, and the refusal named the SHAPE it
  wanted rather than the cause. It now names the key, the file and the line to
  add — and distinguishes a key that is ABSENT because your config predates it
  from one that is MALFORMED because you typed it wrong.
- **Free mode is a one-card sprint.** `close/free.py` was 120 lines re-expressing
  `sprint_close.cmd_land` almost step for step; the duplication is gone, free
  inherits the release-ordering guard rather than taking a fourth copy of it, and
  the tag is cut on the merged sha instead of being a hand-step.
- **The plan review edits the plan instead of arguing about it.** The reviewer
  now writes its findings INTO the draft with their reasons, rather than handing
  them back to the party least able to concede them. Measured across this sprint:
  stories before the change took eight and nine plan rounds; the three after it
  took one each.
- **`spawn` refuses what it cannot read.** A missing `.xp/system.md` read as "no
  bootstrap line" and skipped; a present but non-UTF-8 one tracebacked. Both now
  refuse by name, and the refusal names a command that WORKS in that state — the
  first draft named one that refuses in exactly the state that produces it.
- **A respawned teammate inherits what stopped the last one.** An escalation used
  to cost the successor everything: it re-derived the plan and re-ran the review
  from scratch, though both survived on disk. It now receives its predecessor's
  draft, the findings that stopped it, and the record it filed — and the draft
  lands somewhere `git worktree remove` cannot destroy.
- **The reviewer proposes a patch; the script commits it.** Reviewers are
  read-only on every harness now and emit a patch beside their report;
  `close.py` applies and commits it under the reviewer identity. That retires the
  injected `GIT_AUTHOR_*` credential, the linked-worktree index write a sandboxed
  codex reviewer could not perform, and an after-the-fact authorship scan.
- **The push wall re-checks what a skipped commit hook would have caught.**
  `git -c core.hooksPath=<nonexistent> commit` runs no hooks and exits 0 — a
  silent equivalent of `--no-verify`. `pre-push` ran neither lint nor gitleaks, so
  a bypassed commit carried secrets to the remote. It now re-runs both: the ACT
  leaves no trace, but every gate here is a pure function of the tree, so the
  OUTCOME still can be checked.
- **Smaller, and consumer-facing:** a duplicated `Worktree` label is refused
  naming both lines instead of silently resolving to the first; a missing release
  manifest is reported as missing rather than unreadable; the reviewer's
  wall-clock refusal names `XP_AGENT_TIMEOUT`, the knob that moves it; records
  hold 4,000 chars and the session start names eight of them rather than three;
  and `PROCESS.md` names every skill it ships.

## v0.6.5 — a teammate that stops and says so is escalating, not failing

- **An escalation is no longer reported as a failed run.** `TEAMMATE.md` tells a
  blocked teammate to say so, file a note, and stop — and `spawn.py` then refused
  that exact handback ("the teammate made no commits of its own"), stranding the
  worktree for the lead to salvage by hand. Reported from the field at real cost:
  four runs, three with zero commits, two of them correct escalations, one
  carrying a plan three review rounds deep. A record filed during the run now
  turns that refusal into a reported escalation naming the records to read, the
  work left behind, and exit 3. A teammate that simply did not finish, and said
  nothing, is refused exactly as before — and a run that filed a record and then
  DIED is reported as that, with the harness's exit status, rather than as a stop
  it chose.
- **Python older than 3.11 now refuses by name instead of tracebacking.** Twelve
  of the thirteen shipped scripts died on 3.9 with `unsupported operand type(s)
  for |` — and `python3` on a stock Mac *is* 3.9. The README asked for 3.11+ and
  nothing enforced it, so a consuming project met a TypeError that named nothing:
  `setup.py` could not scaffold, and the SessionStart hook failed before its own
  "never break a session" guard could catch it. Now it says which interpreter it
  found and what it needs — on every entry point, including `plan_review.py`, the
  one leg `TEAMMATE.md` prints, which reached its own annotations first.
- **The v0.6.4 note that the Verify refusal "moved" to the mint was imprecise.**
  It was added at the mint and kept at land — one rule at two depths.

## v0.6.4 — the plan review survives the harness, and says so when it doesn't

- **The mandatory plan review now outlives the call that started it.** Two field
  failures, one per harness, on the same step. Under codex, a shell call's
  timeout is a per-call value *the model supplies* — ~10 seconds by default, and
  a teammate guessed 120s, lost, guessed 180s and lost again against a review
  that runs minutes. Under claude, a headless run ends when the model yields, so
  a teammate that backgrounded the review and yielded orphaned it. `plan_review.py`
  now detaches the review into its own session and waits on it; a call cut short
  loses nothing, and running it again rejoins the review in progress rather than
  starting a second one.
- **A review that dies reaches the lead.** The evidence of a skipped gate is an
  absence, and absences leave no artifact — so a marker is written at launch and
  cleared only when the review's own guards are satisfied. `close.py`'s review leg
  reports it to the lead and puts it in the story reviewer's bundle. Both field
  failures had been caught only by luck; one more commit and a story whose
  mandatory review never ran would have been accepted silently.
- **`unified_exec` is no longer disabled on codex spawns.** It was disabled to
  protect `PreToolUse`, and this plugin ships no PreToolUse hook — what binds a
  codex leg is `close.py` running Verify and the git-hook wall, neither reachable
  from `write_stdin`. An outdated bar with a measured cost.
- **A `Verify:` line whose commands are bulleted below it no longer reads as
  missing.** It parsed empty, indistinguishable from no line at all, and refused
  at *land* — after the story was written and reviewed — saying "has no Verify:
  line" about a card that visibly has one. The refusal moved to the credential
  mint, so an unverifiable card is stopped before a teammate is ever spawned, and
  the two states now say different things. The template that taught the form says
  the line is load-bearing, and a test feeds the shipped card to the real gate.

## v0.6.3 — one implementation of each rule, and room to work in

- **A missing plan reads the same at every leg.** Six commands answer "this
  clone has no plan", and `close.py story <id> land` had lost half of that
  answer — the half naming what to check. It is the leg reached last, so the
  story furthest along got the least help. All six now share one wording, and a
  test runs every leg against a plan-less clone and compares what they say.
- **Internal consolidation, no behavior change.** The status flip, the
  stream-JSON line decode and the record lookup behind `work.py resolve` /
  `archive` each had more than one implementation; they now have one apiece. A
  helper nothing called and a per-harness flag that was true for every harness
  are gone.
- **Budget re-allocation.** The hook layer was allocated 1,000 lines and
  measures 416, so 350 moved to the components that are actually growing. The
  5,000-line total is unchanged — this only corrects a five-sprint-old guess
  about where those lines would be needed.

## v0.6.2 — the bootstrap line the template taught was unreadable

- **`Worktree bootstrap:` is read past markdown emphasis.** `templates/system.md`
  bolds every field it teaches — `**Product**`, `**Stack**`, `**Layout**` — and
  the parser matched the literal substring `Worktree bootstrap:`, which a bolded
  label does not contain: the `**` sits between label and colon. It returned
  empty, and spawn's `if command := ...` skipped the block. No bootstrap, no
  warning, no nonzero exit — a teammate launched into a tree nothing prepared.
  Every repo that wrote the line in the template's own bolded style was
  affected; one written unbolded — the form every test used — was not.
- **An unreadable line now refuses; an absent one still doesn't.** Empty
  conflated "no line" (legitimate — a project may need no bootstrap) with "a
  line I could not read" (a defect), which is what made the above silent. `none`
  stays a legitimate no-op so the refusal cannot block a project that correctly
  has nothing to run. A parse failure refuses BEFORE the worktree is cut, or the
  corrected retry would hit `already spawned` and name the wrong problem.
- **Prose with two backticked spans no longer executes.** The value had to be
  one backticked command, but the match was greedy: the template's own example
  wording — `` `npm ci` or `uv sync` `` — matched end to end and ran verbatim
  under a shell, where the inner backticks are command substitution.
- **The shipped template is now exercised.** Every bootstrap test wrote its own
  unbolded line, so the form the template *teaches* had never once been fed to
  the parser — vacuous by fixture. A dogfood arm takes the template's own label
  verbatim, so a reformat reds here rather than in a consuming project.

## v0.6.1 — the wall stops reporting green having run nothing

- **The scaffolded wall refuses instead of warning.** `hook-lib.sh` had two
  paths that passed a commit having run nothing: a missing `gitleaks` warned
  and fell through, and an unset or still-`EDIT-ME` test tier returned 0. The
  second fired on a *freshly scaffolded* repo — setup seeds `EDIT-ME`, so the
  wall installed, the first commit passed, and no test had ever run. Both now
  exit 1 naming their next action. Reported from the field on a real monorepo.
- **A `#` inside a word is no longer read as a YAML comment.** `tier_cmd` cut
  the tier value at any `#`; YAML opens a comment only at a whitespace-preceded
  one. A tier carrying an inline env var whose password held a `#` truncated to
  a bare `VAR=value` — a valid shell command that assigns, exits 0 and runs no
  test. The same false green as the two legs above, reached from the parser
  instead of the guard. Trailing `  # ...` comments strip exactly as before.
- **`xp-setup` stops naming a hook it declined to write.** Where existing hook
  routing is found, the closing advice no longer says "add your linter to the
  pre-commit hook"; it names the actual task — point `.xp/config.yml`'s tiers
  at the existing wall's own commands, so the two cannot drift into different
  definitions of "fast".
- **`trunk:` — release where you actually integrate.** Sprint close targeted
  git's default branch with no way to say otherwise, so a repo integrating on
  `develop` could open a sprint, land stories, and then be refused at close for
  trying to tag a branch containing none of the sprint. `trunk:` in config.yml
  names where sprints land and releases tag; configured-but-absent refuses
  rather than falling back, since silently releasing to `main` is the failure
  it exists to prevent. Deliberately ONE branch — cutting `develop -> main`
  stays your release process, not xp's.
- **The release identity is now enforced, not just mandated.** v0.6.0 was
  tagged with the manifest still at 0.5.0; since the manifest version keys the
  consumer's plugin cache, that tag shipped the previous copy under a new name.
  `tests/test_release.py` refuses a manifest behind the latest tag, or a
  version with no CHANGELOG entry (constraint 14).

## v0.6.0 — either harness, any role (Sprint 5)

- **Headless plan review** (`plan_review.py`): the last subagent riding a
  harness tool became a config role — `harness/model/effort` like every other
  agent, launched through the shared runner. A codex teammate can now run its
  mandatory plan review (via a claude reviewer — see below).
- **Per-story `Reviewer:` card lines**, alongside `Executor:` — one card can
  say "author codex, review claude" and the next the inverse.
- **Every spawned agent streams**: one runner (`run_stream`) for teammates,
  reviewers, and plan reviewers — live tailable logs per role under the data
  root, native harness transcript pointers recorded, wall clocks preserved.
  Authored by codex (`gpt-5.6-sol`), reviewed by claude — the project's
  original pairing, now the default configuration.
- **The environment file** (`env.json` in the data root): setup seeds it,
  SessionStart refreshes it on both harnesses; processes nothing spawned
  (codex-lead scripts, hooks) resolve the installed plugin root through a
  validating reader that refuses stale or skewed installs loudly.
- **Codex sandbox facts, measured and shipped**: commits from linked
  worktrees need the git-common-dir widening (applied automatically,
  cwd-keyed); the executor leg gets sandbox network access (nested reviews
  need the API); codex cannot nest codex on macOS (upstream app-server
  limitation) — nested spawns route cross-harness by config.
- **`Files:` is a starting map, not a permission list**: implementations
  extend it and report deviations; an undeclared `.xp/` path remains a hard
  stop. (Measured cost of the old rule: ~500k tokens of plan-gate restarts.)
- Fast tier re-pinned at 55s for a doubled suite; 11 deep land-leg
  integration tests moved to the pre-push tier.

## v0.5.1 — free-mode patch release

- Duplicate story ids refuse instead of splitting across readers (the
  scaffold skeleton no longer collides with the natural first id). The first
  release shipped through `close.py free` — the card-less path to main.

## v0.5.0 — usable elsewhere, parallel here (Sprint 4)

- Per-clone execution plans; overlap-based land guards (trial merge, tier on
  the merged tree, ancestor and authorship checks); `[ready]` as a minted
  credential; one release review with angles (find → judge → fix → clear,
  security among the angles); codex as spawnable executor and reviewer with
  measured env-policy pins; codex as native lead (one hooks file, honest
  degradations); free mode.

## v0.4.0 and earlier

- The self-hosting core: story/sprint close pipelines, fixing reviewers,
  the git-hook wall, declarative records with falsifiers, the size ratchet.
