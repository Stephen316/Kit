# Native catalogue evidence binding

Task `A04-CatalogueNativeEvidence` is a bounded research evidence transport repair.
Owner: Codex `/root/fix_native_evidence_binding`; branch `codex/native-capture-evidence-binding`.
Dependencies: accepted native capture artifacts, source hashes and the deterministic public reader.
No native resource is claimed; the root task owns the desktop oracle.
Delivery is [PR #471](https://github.com/TryUniCAD/Kit/pull/471), initially published at `a64530e129f37a1141eb36cb2ccefa9e5ecbf740`.
The bounded exit is complete at `e87ffc717d1a39bd720fd67977883f240fa8e178`, with applicable PR CI and configured approval 6195371472.
The PR remains open. Final documentation-head verification precedes project closure; queue acceptance remains deferred.
Exit: revision-bound worker transport and real capture replay, preserved semantic gaps, current PR CI and configured review.

## Recorded observation

Before repair, capture published `report`, but catalogue decode staged only the accepted receipt and selected bundle.
`DecodeCapture` called `reader_evidence` without independent observations.
This explains the unconditional unavailable inventory label; it does not explain away native semantic gaps.

Four inspected fresh-process reports were 2,068,717–2,596,974 bytes.
Their observed structural sizes were 140,933–182,959 nodes.
The generic `read_json_input` limit is 1 MiB, so explicit bounded report reading is necessary.
The repair retains the parser's 200,000-node and 64-level limits and rejects reports above 16 MiB.

## Verification and limits

Eleven real worker process cases pass, including the oversized report and structural-limit rejection boundaries.
The transport fixture is explicitly unqualified and does not fabricate native acceptance.
An exploratory replay of one fresh-qualified bundle attached observations to all 10 source archives.
The first report is `ce32d0f252a794f10162c3eb6e74bd6d3831e04aefd95aa70e06938db9a0b8ff`.
The report object is 2,068,717 bytes and therefore exercises the former byte-limit failure.

The replay preserves missing name observations, including `Exploded Views 19` in the reader tree but absent from the native traversal.
This is a bounded name discrepancy, not proof of missing design geometry.
The separate [inventory investigation](https://github.com/TryUniCAD/Kit/pull/470) owns its cause and any semantic repair.
The SDK midplane repair in PR #469 remains separate.

The binding records unique name presence and eligible primary extrusion depth only.
It preserves source mass measurements without comparing them with design-only body placeholders.
It retains complete-inventory, native-only, geometry, parametric, control and target-output acceptance gaps.
`portable_complete=false` and `native_acceptance=not_established` remain unchanged.

The exploratory two-report replay completed 24 bundles and 223 archives.
It recorded 6,234 name-presence checks and 96 primary-depth checks.
Results were 6,083 matches, 223 missing native names and 24 scalar depth mismatches.
The report digests were the first report above and `0be3503c6d36b88cf5d4c2c6ac158bb2c078041884f1d94d9b9f581dafc8d244`.
Every archive retained `portable_complete=false` and `native_acceptance=not_established`.
Unresolved records retained 5,689 native-only gaps, 5,912 retained-byte gaps, 282 direction/frame/operation gaps and 112 uninterpreted native codes.
The final source-fingerprinted replay passed the same 24 bundles and 223 archives with unchanged discrepancy counts.
The [replay evidence](ReplayEvidence.json) binds the actual reader source tree, replay command implementation and result digests.
The [depth witnesses](DepthMismatches.json) retain all 24 scalar differences with case, bundle, archive and result identities.
