# Validation that a constant answer passes

**Expectation:** a rule that matches every part of a disjoint validation set reads
the value.

**Actual:** all 30 validation parts of the third boss direction attempt pointed
along +Z. A rule that always answers +Z scores the same, and training had already
shown +Z. The gate reported `validated`.

**Workaround:** count the distinct measured values before trusting a match rate.
`RuleGate.py` now holds a rule when one training value fits the whole validation
set of a field that varies elsewhere. It does not detect smarter shortcuts, such
as a lookup by authoring script, so lineage still needs a review.

Evidence: [Principal plane boss direction](../../Changes/Research/Working/PrincipalPlaneBossDirection.md).
