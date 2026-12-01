# Verify complete conversion intake

The coordinator checked the combined shared, SOLIDWORKS and Fusion revisions through public SDK, CLI, archive and comparison boundaries.

## Reproduction

The [intake verification record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityIntake.json) identifies the published source deltas, complete result tree, runtime, selected suites and report digests.
Reconstruct the preceding record's repaired tree before applying these ordered deltas.
Keep the recorded fixture paths in the persistent sparse selection.

## Verification

The initial run passed 192 of 205 cases in 394.06 seconds.
The other 13 cases failed because sparse selection reapplication removed an applied tracked fixture.
After restoring that directory through the persistent selection, all 13 affected cases passed in 7.14 seconds.
The source/index tree remained `499195b6cf7e64c0aa196eab1b91ded000cdf150`.
Both original reports remain retained.
This evidence does not describe one green 205-case run.

The selected suites include complete JSON conversion intake, filtered-document custody, Fusion source-extension refusal and SOLIDWORKS save provenance.
They also cover the earlier registry, semantic comparison, material correspondence, offset and span preparation boundaries.

The [sparse dependency gotcha](../../Gotchas/Git/SparseIntegrationNeedsTransitiveFixtures.md) explains how selection reapplication can remove previously applied files.
The earlier [expanded verification](ReaderWriterVerificationExpansion.md) retains its separate source-value defect and repair evidence.

## Limits

These results concern the named source revisions and selected component boundaries.
Later publication and parser changes require applicable fresh checks.
Native qualification, complete source semantics and broader reader/writer requirements remain unfinished.
No supported production boundary, merge or queue state changes through this evidence.

The coordinator checked the changed prose against the retained reports and source paths.
Rendered documentation, representative-user evaluation and complete language-standard conformance were not assessed.
