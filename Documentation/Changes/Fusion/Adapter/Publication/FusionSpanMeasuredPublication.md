# Publish measured Fusion circular spans

`convert.adapters.Fusion.PublishSpan(model, candidate, receipt, evidence, target)` verifies offline measurements for the exact archive returned by `PrepareNeutral` and publishes those same bytes. Pass the original neutral `CadDocument`, the retained `SpanCandidate`, receipt JSON bytes, and a mapping from the prescribed evidence basenames to their retained bytes. The destination must be a new `.f3d` path in an existing directory.

```sh
kit publish-fusion model.json candidate.f3d receipt.json measured.f3d --evidence native-evidence
```

The versioned receipt binds SHA-256 digests for the compact canonical Kit document JSON, the prepared archive, and every raw evidence file. The evidence includes the producer and SDK revisions, the Fusion build and executable digest, and independent controls measured before and after the candidate. Both independently edited drivers require fresh reopen evidence for the edited and restored saves. The verifier also checks the typed result-body relationship and stored driver and cap coordinates. Physical properties, inherited material appearance and active finish must agree with the controls. The receipt and evidence supply verification inputs only. The destination receives the original prepared bytes.

The runtime accepts only independently qualified receipt digests. Shared-finish v1 receipts continue to refuse while corrected inherited-material controls are pending. The [separate-finish v2 route](../NativeEvidence/FusionDirectMeasuredPublication.md) qualifies two exact retained receipts. The two existing endpoint brackets completed both driver lifecycles with exact stored caps. Their independent controls used body appearance overrides. Repacking the unmodified raw records for the new verifier refused cyan at the exact native body bounds and red at the native material label. Intrinsic-material equivalence remains unproved. Cuboid measurement continues to use its existing route. [Endpoint save audit](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/EndpointColor/BoundSdkSaveAudit.json)

## Evidence inventory

The shared-finish route uses `fusion-span-native-proof-v1`. The separate-finish route uses `fusion-span-native-proof-v2` with the same envelope and extra intake provenance pins. Both use `model_sha256`, `candidate_sha256` and an `artifacts` object mapping each exact basename to its SHA-256 digest. The evidence directory contains `Intake.json`, six saved F3D archives, and four raw JSON records per stage. The JSON suffixes are `-Task.json`, `-NativeStage.json`, `-Dispatch.json` and `-Transport.json`.

| Stage | Saved archive supplied to the verifier |
| --- | --- |
| `ControlBefore` | `ControlBefore.f3d` |
| `Probe1Candidate` | `Probe1Edited.f3d` and `Probe1Restored.f3d` |
| `Probe1ReopenEdited`, `Probe1ReopenRestored` | Each stage binds the corresponding probe 1 archive |
| `Probe2Candidate` | `Probe2Edited.f3d` and `Probe2Restored.f3d` |
| `Probe2ReopenEdited`, `Probe2ReopenRestored` | Each stage binds the corresponding probe 2 archive |
| `ControlAfter` | `ControlAfter.f3d` |

Probe 1 edits `d1` and probe 2 edits `d3`. Preserve the exact compact neutral JSON hash, all native lifetimes, both independently created controls, and the original generated archive across the full sequence. [Receipt qualification gotcha](../../../../Gotchas/Conversion/Fusion/State/FusionReceiptDigestsNeedQualification.md)

See [body material correspondence](../Preparation/FusionSpanMaterialCorrespondence.md) for the admitted material fields and separate native inheritance evidence.

Every observed body also passes [model-derived native metric checks](FusionSpanNativeMetrics.md).
