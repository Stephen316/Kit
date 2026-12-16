# Circle timeline inventory

The retained [readback command](../../../../Tasks/ResearchCommandLine.md#compare-retained-solidworks-reopens)
now reports the complete P02 feature roster measured by the independent native
reopen. It compares each name, native type and suppression state, including
folders and display objects. It identifies unmatched rows, ambiguous identities
and differences in the order of rows that have unique matches.

The report lists each decoder row's source keyword entries and hashes any
claimed byte spans from the original archive. An opaque definition can match a
roster row while its payload semantics remain unresolved. Existing field checks
and report exit codes keep their established scope. Read `timeline_inventory`
for the roster and order outcomes. The report-level
`timeline_inventory_summary` counts archives with matching rosters and
matching order. The modeling-field checks also compare the measured circle
relations with the decoded relation owners, point IDs and local coordinates.

The two retained Run32 cases with whole-number display rounding showed the
same extra decoder row, `Exploded Views 19`. The source keyword has an empty name
and the decoder reports no feature byte span for it. SOLIDWORKS also enumerates
lights before Markups, while the decoder lists them after Origin. The feature
roster report identifies these differences separately from sketch geometry.


With [the circle scene decoder](https://github.com/TryUniCAD/Kit/pull/623),
80 held-out Run35 archives matched every measured timeline row in order.
Ten Run32 archives also matched both the complete timeline and the newly
compared native coincidence and diameter relations.
