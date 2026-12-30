# System

**Product**: xp-plugin, a light-touch XP process plugin for coding agents on Claude
Code and Codex. One entry point (`xp.py`), nine agent charters, the project's own
git hooks for tests. This repo runs under the plugin it ships.

**Stack**: Python 3.11+, stdlib only in shipped code. Markdown for all prose. Dev
only: pytest, proof, ruff, lefthook, gitleaks.

**Surfaces & acceptance**: CLI (`plugins/xp-plugin/scripts/xp.py` and its
subcommands) and the SessionStart hook. The harness is the pytest suite under
`tests/`, driving the CLI in scratch git repositories with `XP_DATA` set: exit
codes, stdout, and the files and refs left behind. Agent launches are not tested;
every shipped path is walked by hand in a scratch consumer before a release.

**Layout**:
- `plugins/xp-plugin/scripts/xp.py` — the dispatcher; `xpcore/` holds one module
  per concern (config, cards, gitx, launch, bundle, story, land, sprint, release,
  records, session, setup, hooks)
- `plugins/xp-plugin/agents/` — one charter per artifact: planner, plan-reviewer,
  slate-reviewer, executor, reviewer, angle-triage, angle-reviewer, fixer, retro
- `plugins/xp-plugin/angles/` — one file per sprint-review angle
- `plugins/xp-plugin/skills/` — the three skills
- `plugins/xp-plugin/templates/` — what `xp.py setup` scaffolds into a consumer
- `plugins/xp-plugin/{VALUES,JUDGMENT,PROCESS}.md` — injected at session start
- `docs/PLAN-v1.md` — the design authority; `docs/history/` — what came before
- `tests/scripts/ratchet.py` — the size wall the sprint hook runs

**Worktree setup**: `bun install --frozen-lockfile` installs the pinned dev-only
proof CLI. Proof hosts need bun, uv, git and gitleaks.
`tests/scripts/setup-linux-worker.sh` sets up a Linux one. Tasks use
`uv run --frozen pytest` with the locked dev environment. Worker setup uses the
same frozen Bun install. Publish the branch before full-suite Acceptance so
workers can fetch it. Every card's Acceptance ends with `bunx --no-install proof
run --offer`; a hand-made PR runs that command before merging.

**Conventions**:
- Nothing under `plugins/xp-plugin/` names this repo, its caps or any consumer.
- Prose that instructs an agent to run something is a shipped path: run it first.
- Plugin changes are not live until tagged and installed from the marketplace
  cache; run repo scripts by path to exercise the tree.
- Release artifacts (manifest, CHANGELOG, tag) are committed after both harness walks pass
  on the candidate, not first as sprint-close says; a later plugin fix is walked again
  before the release moves on (#333).
- A milestone Measure is run once, before it is written down, against the failure it
  names: for a hub, move lines into a new file with an unrelated name. It must not improve.
- PROCESS.md is at the session-start budget: a card that adds PROCESS.md prose
  names the lines it deletes; never compress unrelated lines to fit.
