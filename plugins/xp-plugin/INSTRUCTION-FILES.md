# Where a project's agent instructions go

Plugin delivery and native harness discovery are separate. This guide describes both;
size targets marked *(judgment)* are advice, not enforced limits.

## Who receives what

“Lead” is the session you talk to. “Role” is an agent `xp.py` spawns. “Whole” below
means placed in the plugin prompt without plugin truncation, subject to harness context limits.

| Plugin source | Lead, either harness | Role, either harness |
|---|---|---|
| VALUES, JUDGMENT | whole | whole |
| PROCESS | whole | no |
| `.xp/constraints.md` | head, within session-start room | whole |
| `.xp/system.md` | no automatic delivery | whole |
| Session digest (`session.md`) | through `recover` | retro evidence |
| Card, plan, findings | authors or reads as needed | only those supplied by the calling stage |

`constraints.md` is the only project file the plugin automatically delivers to both
lead and roles. The lead should read `system.md` before writing a slate.
The guide itself is read on demand; it is neither injected nor scaffolded.

Native discovery also applies to launched roles; the plugin does not disable it.
Defaults below depend on harness version, settings, file location and exclusions.
See [Claude memory](https://code.claude.com/docs/en/memory) and
[Codex instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md).

| Native source | Claude lead and roles | Codex lead and roles |
|---|---|---|
| `CLAUDE.md` | discovered project instructions by default | not a default discovery filename |
| `AGENTS.md` | current versions support it; default choice depends on CLAUDE files above/in the working directory | project chain from root to working directory |
| Private `MEMORY.md` index | when auto-memory is enabled and available at its configured location | no Claude memory loading |

Claude can use CLAUDE files, AGENTS files or both, depending on settings. A project's
native imports may also deliver `system.md`; that is separate from plugin delivery.

## Share instructions with Codex

Codex checks `AGENTS.override.md`, then `AGENTS.md`, then configured fallback names,
one file per directory. `CLAUDE.md` can be configured as a fallback; it is not one by default.
The project chain has a configurable aggregate budget, 32 KiB by default, not per file.
A short AGENTS note saying “read CLAUDE.md” delivers only the note until the model
chooses to open the file. A committed `AGENTS.md` symlink to `CLAUDE.md` shares one
source where checkout symlinks are supported; verify this on each platform.
Alternatively maintain AGENTS as the shared source and import it from CLAUDE for
Claude sessions that need that bridge. Avoid two independently edited copies. *(judgment)*

## Where a new rule goes

Ask in order; stop at the first yes.

1. **Can a hook, lint rule or test enforce it?** Put it there, remove prose it replaces.
2. **Would reversing it make this a different project, and must lead and roles obey it?**
   `constraints.md`, one or two lines, no history.
3. **Does a role need it to plan, build or review?** `system.md`: stack, surfaces,
   acceptance, layout and conventions without a gate.
4. **Is it how the lead runs the work?** Put a short rule in the project's native
   instructions (`CLAUDE.md`/`AGENTS.md`). Put a procedure beside its script, with
   one line naming when to read it. Assign responsibilities explicitly; roles can
   also push and create worktrees. *(judgment)*
5. **Is it machine- or person-specific?** Private memory, subject to its settings
   and location. Never make it the only copy of a shared project rule. Claude roles
   may receive that index; keep material they should not see out of it.
6. **Is it where work stands today?** The session digest: intent, surprises, tack,
   next. Under 30 lines. Move standing rules to their owner at close.

For card-writing rules that both lead and reviewers need, keep one named section
in `system.md` and have the lead read it before writing a slate. *(judgment)*
A retro first prefers enforcement, then changing or deleting an existing rule line.
New rule text names what it replaces or removes. A written rule broken again is
enforced, replaced or deleted, never lengthened.

## constraints.md: using the cap

Session-start reserves 9,900 bytes for its entire output. Plugin prose comes first;
constraints get the remaining room, with a truncation marker if the tail is cut.
Roles still receive the whole file. Keep the most important items first.
The template budgets 4,000 UTF-8 bytes; stay within it rather than spending spare
room that plugin prose, version strings or paths can consume. *(judgment)*

Run from the project root, substituting the actual xp.py path from the banner:

```sh
env -u XP_AGENT python3 <plugin root>/scripts/xp.py session-start
wc -c .xp/constraints.md
```

Look for `[constraints.md truncated`. Unsetting XP_AGENT matters: role launches
suppress redundant session-start injection. One item, one rule; remove incident
history, dates, quotations and gate-enforced rules. Adding an item means removing
or merging one; drop first the one whose gate now exists. *(judgment)*

## system.md: keeping it small

Every role prompt carries the whole file. Start from the template's six fields.
Under 10 KB is a reasonable target; at 20 KB, audit. *(judgment)* Remove in order:

1. **History:** incidents, dated rulings, quotations. Git and retros hold it.
2. **Measurement records:** timings, baselines, hashes. Keep beside the measuring script.
3. **Tool reference:** move beside the tool; leave one line saying when to read it.
4. **Lead-only procedures:** move to a named document; keep role responsibilities explicit.
5. **Gate-enforced rules:** use the gate's failure message as the instruction.
6. **Long procedures for one role:** keep the rule, link the worked procedure. *(judgment)*

Keep product, surfaces, acceptance, layout and conventions without gates.

## Native instruction and memory sizes

Claude recommends keeping CLAUDE files under 200 lines. Imports organize content
but still load it. Subdirectory CLAUDE files load on demand; Codex's project chain
is built at startup through its working directory. Keep scoped rules near their code.
Say a rule once; conflicting copies weaken adherence. *(judgment)*

| File | Limit or target | What to inspect |
|---|---|---|
| `constraints.md` | 4,000-byte template budget within session-start room | command above; no truncation marker |
| Codex project chain | 32 KiB default aggregate, configurable | all discovered files and overrides, not one file's size |
| Claude `MEMORY.md` | first 200 lines or 25 KB when enabled | index line/byte counts; move detail into topic files |
| `CLAUDE.md` | no plugin budget; Claude skips files over 4 MiB | native settings and context; aim under 200 lines |
| `system.md` | no plugin budget | byte size multiplied by role launches |
