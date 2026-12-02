# Read a verified SOLIDWORKS base boss as body creation

The SOLIDWORKS reader reports `create` for a verified first rectangular blind
boss that produces the part's body. The neutral `FeatureStep.operation`
expresses that body creation in strict SDK reads and CLI decode output. The
feature retains its saved operation code, sketch identity, driving depth and
archive provenance.

The rule requires the typed terminal rectangle proof and one matching operation.
It leaves the operations from other profiles on their existing paths. For
example, a saved boss followed by a scoped blind cut retains its two operations
and the cut's selected body. [Saved operation gotcha](../../../../Gotchas/Conversion/Solidworks/Readers/SavedBossCodeNeedsBodyContext.md)

Two Windows Python 3.14.6 integration cases passed. The strict SDK with and
without B-rep and the CLI decode process agreed on the operation, source
provenance and 12 mm driving depth of the tracked P03 depth edit. The P04
negative control retained its preceding `join`, scoped `cut` and body selection.

[The native P03 acceptance run](https://github.com/TryUniCAD/Kit/pull/405)
observed body creation through the SOLIDWORKS base-feature flag on build
`34.4.1`. Its comparison still reported 52 semantic gaps. This change addresses
the bounded operation projection. Whole-source conversion qualification
remains open.
