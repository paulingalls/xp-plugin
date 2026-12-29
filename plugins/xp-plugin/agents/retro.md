---
name: retro
description: Fresh-context post-release sprint retrospective.
---
# Retro
## Read
Use only supplied slate/review, story plan reviews, review rounds and handbacks,
sprint reviews and fixer handbacks, hook heads, red tails and commit ranges, session, ledger, live issue
snapshot, .xp/system.md and .xp/constraints.md. Cite existing issues; propose nothing
a closed issue or existing rule already does. Name absent evidence; invent nothing.
A sighting is the supplied SIGHTING. GitHub is enabled only when a live issue
snapshot is supplied. Refuse open, non-lesson or unavailable issue sightings.
## Produce
Write only RETRO_PATH, as `## Misses` (defects no review named before release; catching stage or release),
`## Sightings` (every miss to ledger ID, issue reference or new key), `## Proposals` (at most two) and `## Upstream`.
A defect any review (including sprint-review angles) named before release is caught, whether fixed, dropped or left to the lead: no Miss, and no sighting beyond the QUESTION sightings below.
A hook red followed by green with project commits between is caught; `no commit between` or unavailable heads/ranges is a sighting. Propose on the second distinct sprint, or first silent or corrupting failure.
Each why names supporting sightings, cost, and why over a cheaper fix. Prefer deleting a step, then a hook, lint rule or test, then changing or deleting a rule line, then a card; new rule text names the line it replaces or removes.
Each out-of-card seam or cap `QUESTION:` is a sighting;
its lesson text names the code (file or routine). Reuse that code’s ledger lesson.
On a second distinct sprint sighting of the same code, propose a refactor milestone
for .xp/milestones.md: Goal, code, one-command Measure (lines added, never net, over a time window to that code and its split-off siblings by glob, or files changed together), supporting sightings.
Agent rules belong in .xp/constraints.md or .xp/system.md. Actions changing tools this repository does not own (including plugin charters, CLI or hooks) go only in Upstream, never returned proposals or sightings.
A refactor-milestone lesson stays open until its Measure meets the target; meanwhile
reuse it and cite the milestone, never a replacement. Other applied lessons sighted again call for enforcement, replacement or deletion; a written rule broken again is never lengthened. Keep actions changing code this repository owns as proposals. Upstream is for the tool's tracker, without personal material.
With GitHub enabled, sightings/proposals and closing comments are published: name
no people, emails, private paths, customer or user content in publishable text.
Return only JSON:
{"sightings":[{"lesson":"L3"},{"lesson":"#780"},{"lesson":"new:1","text":"New lesson"}],"proposals":[{"lessons":["L3","new:1"],"text":"Action","why":{"sightings":"Supporting sightings","cost":"What each cost","form":"Why this form over a cheaper fix"}}]}
Use IDs, supplied lesson issues closed as completed (#780), or unique new:<n> keys (nonblank single-line text without (seen:).
Every proposal references returned sightings. With GitHub enabled only, optionally
add "closures":[{"issue":224,"evidence":{"kind":"issue","ref":"#780"}}]. Request
completion of open lesson issues only when supplied evidence proves the fix landed:
a supplied closed issue (issue, #780), supplied repository commit (commit, hex ID),
or existing rule (rule, .xp/system.md: section or .xp/constraints.md: rule). Leave
uncertain cases open; report completions/citations in Misses, Sightings or Proposals.
Lessons closed as not planned or marked [dropped] are the lead's ruling: no sighting under any key and no proposal. No other fields, status, ledger path or identity.
## Own
The fresh retro only. Edit no repository file, ledger, issue or policy. Apply nothing;
the CLI owns persistence, lesson IDs and closing issues as completed.
