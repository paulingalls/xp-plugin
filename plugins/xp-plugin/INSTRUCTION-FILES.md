# Where a project's agent instructions go

Two things deliver instructions: the plugin, and each harness loading its own files.
Harness facts are defaults, checked with Claude Code 2.1.358 and Codex 0.180.0; settings
can change them. Lines marked *(judgment)* are advice, not enforced limits.

## Who receives what

"Lead" is the session you talk to. "Role" is an agent `xp.py` spawns.

| Source | Claude lead | Codex lead | Claude role | Codex role |
|---|---|---|---|---|
| Plugin VALUES, JUDGMENT | whole | whole | whole | whole |
| Plugin PROCESS | whole | whole | no | no |
| `.xp/constraints.md` | head, up to the room left | same | whole | whole |
| `.xp/system.md` | **no** | **no** | whole | whole |
| `CLAUDE.md` | whole | only through `AGENTS.md` | whole | only through `AGENTS.md` |
| `AGENTS.md` | only when there is no `CLAUDE.md` | within the 32 KiB chain budget | only when there is no `CLAUDE.md` | within the 32 KiB chain budget |
| Claude private memory index | yes | no | **yes**, on the lead's machine | no |
| Session digest (`session.md`) | through `recover` | through `recover` | retro only | retro only |

- `constraints.md` is the only project file the plugin itself delivers to all four.
- The lead writes cards and never receives `system.md`: read it before writing one.
- `CLAUDE.md` and private memory are not lead-only: Claude roles load both.

Sources: [Claude memory](https://code.claude.com/docs/en/memory),
[Codex instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md).

## Share CLAUDE.md with Codex

| `AGENTS.md` is | Codex gets | Claude gets |
|---|---|---|
| absent | nothing from `CLAUDE.md` | `CLAUDE.md` |
| a symlink to `CLAUDE.md` | the same text, in context at the start | `CLAUDE.md`, once |
| a note saying "read CLAUDE.md" | the note; the rest only if the model opens the file | `CLAUDE.md` |

Commit the symlink, so worktrees carry it. Codex reads one file per directory from the
root down, `AGENTS.override.md` before `AGENTS.md`, and 32 KiB is the default for all of
them together (`project_doc_max_bytes`). Past it the rest is cut, with a
warning in the role's log: shorten the files or raise the setting.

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
