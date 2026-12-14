# SOLIDWORKS primary extrusion dimension consumption

The public SOLIDWORKS reader now applies its existing `Primary` selection to the bound length dimensions when constructing an extrusion operation. Previously, XML dimension order could choose a start offset, wall thickness or second direction instead. The depth value and its retained native depth-copy offsets now use the same selected dimension. Other parameters remain present.

Use the existing public `open_document` API or `kit decode`; no configuration changes are required.

## Verification

The real research decoder worker replayed 24 accepted capture bundles containing 223 source archives. All 96 eligible primary-depth comparisons matched independent native observations, including the 24 former mismatches. The 223 missing-name comparisons and every source measurement were unchanged. All samples remained unresolved, with `portable_complete=false` and `native_acceptance=not_established`.

Eight public-reader integration cases passed: four receipt-pinned competing-dimension sources and four existing first-boss/control cases. [Research evidence](../../../../../re/solidworks/DepthPrimary/Findings.md) records the source fingerprint, replay procedure and limits. PR CI and configured review are recorded on the delivery PR; merge-group acceptance is deferred.

## Limits

This repairs consumption of the existing primary-selection policy. It does not prove that the policy's native-offset preference is a general field-ownership rule. The full typed graph still rejects these saved modes. No new dimension-name, byte-offset or corpus-fitted rule was added. Offset starts, thin walls and second-direction semantics still require complete typed ownership, generalization and target-application acceptance. Source scalar agreement does not qualify a native conversion.

## Bounded completion record

The owning automation register records the satisfied bounded exit and exact approved implementation revision.
The completion audit preserves unproven general ownership, native conversion and queue acceptance requirements.
Final documentation-head CI and configured review precede project closure.

Integration with main `67b81dd9fd19eef4486f3d67e381efb38a5b3d75` retains
the newer native-operation fields and their defaults while using the selected
primary dimension for both depth and depth-copy ownership. Current-head CI,
configured review and queue acceptance must verify the combined revision.

## Merge follow-up

The 5 December 2026 conflict repair preserves this task's planning claim and the independent desktop batch and CodeQL records from main. All planning views were regenerated from the reconciled sources. The reader implementation is identical to the existing PR head. Fresh hosted CI, configured review and native queue acceptance remain required.
