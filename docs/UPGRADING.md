# Upgrading

Older migrations, moved out of the [README](../README.md). For a routine update, see
[Updating](../README.md#updating).

## Upgrading from 0.x

1. Finish in-flight work on 0.36.x before installing v1; no state migrates. Edit the
   existing `.xp/` in place: setup is for fresh repositories and refuses an existing one.
2. Update each installed harness:

   ```bash
   # Claude Code
   claude plugin marketplace update xp-plugin
   claude plugin update xp-plugin@xp-plugin

   # Codex
   codex plugin marketplace upgrade xp-plugin
   codex plugin add xp-plugin@xp-plugin
   ```

   Restart to load the update. In Codex, re-approve plugin hooks with `/hooks`.
3. Edit `.xp/config.yml` against [Configuration](../README.md#configuration) and the
   [config template](../plugins/xp-plugin/templates/config.yml). Explicitly choose
   `versioning: on`, `off` or `notes`; with `on` or `notes`, set `version_files` and
   add a `CHANGELOG.md`
   whose first `## ` heading names the current version if the project has none. Remove `tests`, `sprint_cap`,
   `release`, `preflight`, `constraints_chars_cap`, `profile_target`,
   `teardown_timeout` and `review`: unused keys are silently ignored. Remove the `finder`,
   `verifier` and `closer` seats; `angle-reviewer` replaces the sprint review seats and
   falls back to `reviewer`. Keep the required seats; Configuration lists the optional ones.
   Keep `lifecycle_command` as a shell line (v0.36 ran an argv). Move `.xp/system.md`'s
   Worktree bootstrap and teardown commands into `worktree_setup` and `worktree_teardown`;
   remove those labelled lines from system.md.
4. Move test commands into the project's existing hooks: quick checks at pre-commit,
   broader checks at pre-push, the release suite at `sprint`, optional expensive checks at
   nightly. Move the old `preflight` command to the start of the `sprint` hook. Add lefthook `sprint:` or an executable `.githooks/sprint`, according to the
   existing routing. Adapt the [lefthook template](../plugins/xp-plugin/templates/lefthook.yml)
   or [plain sprint hook](../plugins/xp-plugin/templates/githooks-sprint); preserve existing hooks.
   Delete hook steps that read a removed key (`tests`, `constraints_chars_cap`) or call a
   0.x plugin script: with the key gone they refuse every commit.
   If the hooks scan no secrets, adopt the template's gitleaks jobs (pre-commit,
   pre-merge-commit, pre-push); setup adds them only to new repositories.
5. Convert open cards from `Verify:` to `Acceptance:`; retire cards about removed 0.x
   machinery. Preserve applicable acceptance obligations. Re-file each open 0.x bug or debt
   with `xp.py bug` / `xp.py debt` (falsifier included), or drop it with a reason: v1 reads
   only its own record headings, so 0.x records remain in `<data>/work.md` as history and
   never appear as open in `xp.py recover`.
6. Apply the [constraints template](../plugins/xp-plugin/templates/constraints.md) items to
   the project's constraints.
7. Rewrite the project's own agent instructions (CLAUDE.md, AGENTS.md, process notes) that
   name 0.x commands such as `spawn.py`, `close.py` or `Verify:`. Agents read them every
   session, and they outrank what they remember of the plugin.

## Migrating issue records to 1.7.0

Projects that file records as issues set `github_issues: on` in `.xp/config.yml`.
Unset or off keeps new bug/debt records local and makes recover entirely local.
Numeric refs require the opt-in; nonnumeric refs resolve local records, including
older IDs. Existing issue pointers still receive post-merge updates when off.
To share an older local record, file it again after opting in, then resolve its
old ID with a green falsifier pointing at the new issue.

