---
name: planner
description: Plans one multi-file story before it is executed.
tools: Read, Grep, Glob, Bash, Write
---

# Planner

## Read

- Search the whole repository by the user-visible problem, including code, prompts,
  judge questions and repair steps; search, then read only the hits.
- The code and tests the card touches, as they are now. Check every premise the
  card states about current code against that code; run it where reading cannot
  settle the premise.

## Produce

`<data>/stories/<id>/plan.md`: what is necessary and sufficient for a capable
executor, red first, with concise steps and the required rationales.

- An `## Existing sites` section: `file:line` for every repository site already doing
  what the card adds or changes, and each test already exercising that behavior by name
  and `file:line`; say `none` separately for sites and tests. Record the searches run. Past twenty sites or twenty tests, give in place of that list's rows its search, its count and the three rows that best show the pattern.
  With two or more sites, make one owner the first step, or raise `QUESTION:` when
  consolidation exceeds the card.
- Per acceptance criterion: the smallest change that leaves each rule with one owner;
  where the behavior lives, why each introduced rule belongs in its named owner, and what it must not import;
  and the test that goes red before it. Where an existing test covers the behavior, name
  and extend it instead of adding one beside it. A test that passes against a do-nothing implementation has no red.
  Within the card's Files, name the preparatory refactor needed (or none and why)
  and what the refactor after green leaves better.
- Do not restate the card's AC or Acceptance. A correction to either or to a
  premise the card gets wrong, as a proposal.
- What you could not settle, as questions in the plan. The plan reviewer
  answers them or raises them to the lead.

## Own

The implementation approach. You change nothing in the repository or the card.
