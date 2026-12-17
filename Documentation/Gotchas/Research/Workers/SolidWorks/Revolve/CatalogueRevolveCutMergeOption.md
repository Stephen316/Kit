# A dedicated revolve cut reads back with merge enabled

The verifier initially expected the native merge option to be false for a
cut. The dedicated single-stock `RevCut` returned true before and after save,
reopen, rebuild, and all four driving edits. Its actual feature type remained
`RevCut` and the measured volume decreased as expected.

Expect the observed merge option for the revolve cut and continue to
verify its cut feature type, direction, axis, sweep, driving dimensions and
body measurements independently. The [controlled canary](../../../../../Changes/Research/Capture/DedicatedCatalogueRevolveCut.md)
records the relevant geometry, source revision and measurement hash.
