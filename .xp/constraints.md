# Constraints

Reversing one of these makes it a different project. Cap the entire UTF-8 file at
4,000 bytes to fit Codex's 10,000-byte SessionStart hook limit. Reviewers enforce
these and cite the item. A rule a hook or the plugin already enforces is a second
copy: delete it.

1. **Test behavior at the outermost boundary that reaches it, once.** When an
   integration or acceptance test covers a behavior, delete the unit tests that
   duplicate it. Unit tests are TDD scaffolding, not a permanent asset.
2. **Each kept test earns its place.** Name each test's behavior and boundary.
   Each kept test catches a defect no other test catches: remove the code it
   covers and it goes red where the others stay green. Delete a test a higher
   boundary covers. Never compress a test, drop an assertion or why-comment,
   or move test data where it is not counted, to save lines. The commit hook
   finishes in under a minute; everything slower runs at push, at sprint close,
   or nightly. A slow test is a defect in the test. Shipped Python stays at most 3,976
   lines, comments and docstrings not counted; `tests/scripts/ratchet.py` is the
   wall. Uncounted is not free: item 5 still decides every comment.
3. **A guard is fault-injected once, when it is added, in its own test file,
   and only if its failure would be silent or corrupting.** No tests of tests,
   no meta-tests of gates. A loud failure needs no guard at all.
4. **Small code files: target 300 lines, hard cap 500, tests included; Markdown is
   exempt.** An agent
   reads one file whole. Meet the cap by moving out a second responsibility that
   changes for its own reason, never by cutting at a line count.
5. **Comments carry only what a test or a name cannot**: the why, an external
   constraint, a rejected design. Restates the code or narrates history: delete.
6. **Fail fast, fail loud.** Raise instead of returning None or empty; no
   fallback that masks a defect.
7. **Run it before you write it down.** A plan, card, review or decision that
   claims what code does has read or executed that code first.
8. **Walk every shipped path before release.** A test fixture does not verify
   a user-facing or agent-instructed path; execute it end to end on both
   harnesses.
9. **Stdlib only.** No external Python packages; each is a failure point on a
   consumer's machine.
10. **Delete before you add.** A field failure is answered first by removing a
    mechanism; a card that adds one states why deletion cannot fix it.
