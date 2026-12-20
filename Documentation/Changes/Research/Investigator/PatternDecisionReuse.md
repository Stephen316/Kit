# Recheck retained decisions when the pattern control roster changes

Resume through the existing investigator progress index. A change to
`PatternControls.py` marks prior correlation, failure grouping, stream
inventory and native capability decisions for revalidation. It neither
starts a capture nor releases an attempt.

Offline replay loaded two saved decision directories against two Git
revisions differing only in the control roster. Before the fix, both
failure grouping and native recipe inventory were reusable across the
change. After the fix, both required revalidation and the unchanged
revision still reused both. This checks decision history only.

See [the dependency gap](../../../Gotchas/Research/Investigator/PatternPolicyReuse.md).
