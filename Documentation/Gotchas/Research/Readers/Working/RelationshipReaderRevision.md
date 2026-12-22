# Relationship comparison needs a reader with ObserveBody

`TypedSupports.py` calls `ReadNativeLink` with `ObserveBody`. The reader in
the same tree at `a841c1fa81` has no such argument. Selecting that checkout
as the working reader gives a `TypeError` that is stored as an ordinary
relationship hold. Five of eight checked parts showed it.

Point `reader.root` at a revision that has the argument. The branches of
PR #751 and PR #753 both have it. The same parts then returned real
comparison holds. [Gap ranking](../../../../Changes/Research/Working/GapRankingAndExperiments.md)
reports this wording as `tool_fault`, so it is not mistaken for missing
format knowledge.
