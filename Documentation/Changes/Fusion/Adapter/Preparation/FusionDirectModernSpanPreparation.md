# Prepare a circular span with a separate body appearance

`PrepareNeutral(model, FinishMode="direct-modern-v1")` and the matching CLI flag prepare an archive in which the body's effective finish is a separate document-owned appearance. The default `shared` strategy still links the body to the intrinsic finish.

```sh
kit prepare-fusion model.json candidate.f3d --finish-mode direct-modern-v1
```

The versioned strategy authors the same bounded one-body, two-driver circular span. The neutral model supplies the physical material name, density and effective RGBA. The constructor derives the intrinsic albedo and both finishes' other scalar settings from the typed opaque material schema. It allocates a separate body appearance and attaches it to the body and its material manager. Strict reread checks the input geometry, driver roles, body and material links, physical name, SI density and effective color. Native-source metadata remains outside this model-only path. [Authored material correspondence](FusionSpanMaterialCorrespondence.md)

The earlier sealed experiment established that Fusion can preserve the generated separate relationship. In six fresh processes Fusion opened and rebuilt the shared and separate candidates. It saved and freshly reopened the separate candidate after editing and restoring its active color without changing its intrinsic color. The experiment's magenta marker served to reveal an accidental fallback. The production preparation strategy uses the opaque schema's intrinsic default. The independently authored diagnostic control differed in geometry and density. [Diagnostic packet](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctModernAppearance/README.md)

Prepare only to a new destination. The staged result is unqualified. A separate candidate requires its own revision-bound native controls, two independent driver edits and restores, strict rereads of all saved states, and a qualified receipt before any measured publication. [Measured span publication](../Publication/FusionSpanMeasuredPublication.md)

The independent readback binds the six process lifetimes, archive saves, compatibility alias and selected appearance roles. [Typed native diagnostic audit](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctModernAppearance/NativeSemantics/README.md) The new discovery and holdout use separate endpoint colors, geometry and material densities. [Frozen target requests](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctTargetModels/README.md)

The SDK and both CLI entry points passed process coverage for the separate appearance strategy. The two exact model-only generated candidates passed strict source, driver, color and stored cap rechecks and completed their independent native brackets. [Measured separate-finish publication](../NativeEvidence/FusionDirectMeasuredPublication.md) [Sealed native candidate pins](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctTargetModels/NativeCandidatePins.json)

The first blue native reference attempts stopped at stock-library selection before a candidate open. [Stock intrinsic default observation](../../../../Gotchas/Conversion/Fusion/Materials/FusionStockMaterialsMayLackIntrinsicDefault.md)

The [offline material role checks](../NativeEvidence/FusionDirectModernMaterialChecks.md) record the supported live and saved evidence separately.
