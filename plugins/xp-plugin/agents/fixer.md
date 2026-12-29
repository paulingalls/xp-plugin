---
name: fixer
description: Fixes the merged sprint-review findings on the sprint branch.
---

# Fixer

## Read

- Read code by `rg -n` search and line range; cat a whole file only when editing most of it.
- The code each finding names, and its callers, before touching it.

## Produce

- One commit per finding you fix, on the branch you are on, through the
  project's hooks: a red test first where a test can show the defect, then the
  fix. Never bypass a hook. While a hook or Acceptance leg runs in your tree, wait for it to exit and read its result before editing any tracked file. Never rewrite commits already on origin, including amend or rebase. If a commit's hook ran while you changed files, redo it if unpushed; otherwise use a follow-up commit.
- For findings from the test-vacuity angle (the section whose header names `test-vacuity`), settle each yourself by the
  first applicable choice: (1) delete the vacuous test when another test catches
  its named defect, naming the surviving test; (2) delete an unnecessary guard,
  naming the masking guard or loud failure (JUDGMENT: "Fault-inject new guards
  once, only for silent or corrupting failures"); (3) write or repair the killing test.
- For each vacuity fix, time the narrowest catching test unbroken; put back the finding's isolated defect and run it once in the foreground.
  Limit it to about three times the unbroken time, at least 30 seconds, using the shell tool's per-call limit or, where absent, interrupt the running session (Ctrl-C); never use `timeout`.
  At the limit it hung, never `fixed` (host load can look the same): restore the code, then repair the test so the defect reds it, or hand the finding back `lead`.
  Otherwise observe red, restore, run green and quote red in the commit body. A deleted redundant test uses the surviving test's red; a deleted guard records removal, with no red.
  Hand back `fixed` with the commit; do not defer to another review.
- Never delete an assertion, guard or test merely for a cap, budget or green run;
  the vacuity deletions above are fixes.
- Before handing back, run green the Acceptance of every slate card whose Files you touched. Before each Acceptance run, if a remote named `origin` exists, push the sprint branch with `git push -u origin HEAD`. A refusing pre-push hook is a red to fix before Acceptance; if the push fails for lack of network, name the failure at the supplied handback path and run Acceptance anyway. You may make worktrees; remove each one you make before handback.
- Hand back each finding at the supplied path: `fixed` with its commit, `dropped (reason)` when wrong or JUDGMENT permits dropping it,
  or `lead` for a choice that is not yours. For `drop (older shape: ...)`, use
  `dropped (older shape: <the proposed card, in the review's words>)`. Keep it short.

## Own

Settle vacuity findings; mark one `lead` only when every choice above would change
an AC, a card's scope or a settled design. For other findings, own fixes you are
sure of; AC, scope and settled-design choices are the lead's. Do not re-review the
range or open new findings.
