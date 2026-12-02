# SOLIDWORKS warm saved Boss prism verification

The research verifier checks six SOLIDWORKS 34.4.1.1011 saves against a
rectangular prism derived from the typed sketch and signed blind Boss. It
binds exact active partition and geometry record identities, oriented faces,
cap placement, line parameters and trim incidence, then compares them to
the captured fresh reopen measurements.

The analytic check rejects three incompatible partition substitutions. A
different saved partition with identical oriented geometry passes the
comparison. The SDK keeps all four substitutions unattached. All eleven
P04 Cut controls retain their existing linked results. The
[evidence and replay command](../../../../../re/solidworks/records/WarmSavedBossPrismEvidence.md)
record the scope and the remaining native ownership work.
