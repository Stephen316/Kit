# Native sketch ownership comparison expectations

The existing native sketch ownership process cases now expect `unresolved` and direct-comparator exit `3` when only the sketch provenance changes. Native identity and source-span evidence do not form portable semantic fields. Both inputs retain the same typed graph, so withholding an unsupported ownership observation does not establish a semantic difference.

Candidate `2a560a9707523e55abda413e56c1f53bf6e3f762` failed these cases in [shard 13](https://github.com/TryUniCAD/Kit/actions/runs/46813347745/job/143229252810) and [shard 8](https://github.com/TryUniCAD/Kit/actions/runs/46813347745/job/143229252806). The fixtures expected `different` and carried a stale issue-inventory seal. The comparator and decoder are unchanged by this repair.

Each repaired case requires 57 graph matches, no field or reference differences, no unmatched nodes, all 191 unresolved source issues including 25 native-only records, and the exact ordered issue-path/reason seal. It still requires one complete ownership observation on the original input and none on the identity or span mutation. The ordered constraints and parameter references remain checked.

All 46 selected real-process ownership, semantic comparison and direction cases pass in 16.14 seconds with CPython 3.14.6. Black, steering, Mypy and Pyright pass the changed test. The [receipt](NativeSketchComparisonExpectations.json) binds the tested bytes to committed repair `c09d5351d12099ff61a0081769a678a48f2e8664` and retains both detailed-report hashes. Historical graph implementations also produce the same issue inventory and zero semantic differences from these current-decoder inputs; this check does not reconstruct historical decoder behavior.

See the [comparison gotcha](../../../../../Gotchas/Research/Comparison/ProvenanceOnlyComparisonStatus.md). Fresh hosted checks, review and complete merge-group acceptance remain required. Independent semantic qualification and native CAD acceptance remain unestablished by these comparisons.
