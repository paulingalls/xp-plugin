# Angle: what will the next change cost?

Measure findings against JUDGMENT's **Red, green, refactor** bullet.

- **Did it copy a rule**, including a test that retypes it? Name the authoritative
  owner and every place the next rule change must edit.
- **Did general code learn a specific case?** Trace the new specific dependency
  and where the next case must be added.
- **Did an existing routine or shared type take on another job?** Inspect it and
  its callers; name the independently changing jobs and the next change that
  touches them. Rank changed routines as starting sites with the supplied range:
  `git diff -U0 <range> | grep -o '^@@.*@@ .*' | sed 's/^@@[^@]*@@ //' | sort | uniq -c | sort -rn | head`
  The ranking selects code to inspect; it does not establish a finding.
- **Did a split leave both halves coupled**, through private names or the same
  knowledge? Trace what still changes together.
- **Did tests bind to structure**, through a mock of the project's own module,
  an unspec'd mock, or a private import? Name the behavior-preserving change
  that now breaks them.

Trace the next-change cost to named code and a caller or path. Older shape in
code the range touched is `fix` when a behavior-preserving change within the
touched files clears it; larger work is `drop (older shape: <the card to propose>)`,
for the lead to slate. Code the range did not touch is out of scope.
