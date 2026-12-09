# Angle: checks that cannot fail

A check that cannot fail against the defect it names certifies a falsehood.

Run each mutation's check once, one at a time, in the foreground, with the narrowest command that reaches the test, never under `timeout`, `&`, xargs/parallel or a backgrounded loop; restore the code before the next mutation; a hang is a finding.

For every guard, assertion, validation and test this diff adds or changes:

- **Name the defect it catches**, put that defect back, and trace whether the
  check fires.
- **Drop each operand of a guard on its own**, isolating each site; a red
  through input shared by two sites covers neither.
- **Would it pass against a do-nothing implementation?** Give the mutation.
- **Does it construct the condition it claims**, or observe ambient state: a grep
  for an identifier, a value the fixture itself just set?
- **Does the assertion discriminate?** A pre-existing failure that produces the
  same outcome makes the test unable to tell the two apart.
- **Does the selector match anything?** A filter that matches nothing reports
  success; a suite that ran zero tests is a green that means nothing.
- **Does it run on the path that matters**: the default path, the error path,
  the path a real caller takes?
- For each test the range adds or changes, does another test already catch its
  defect? Name both tests and the shared defect.
- Was an assertion, case or why-comment dropped, or a test compressed, to save
  lines? Name the dropped check or comment, or the compression. A compression is
  a finding even when every mutation still fails: the failure no longer names
  which part broke.

For each AC clause, record its credited test, make its setup step or assertion
input a no-op on a scratch copy, and report a still-green result as a finding.
Restore each mutation before the next.

Report the check, the defect it claims to catch, and the mutation that leaves it
green.
