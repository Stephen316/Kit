# Sketch relation capture offline evidence

Native qualification is not established. This package covers executable authoring and reopen-check code for all 16 written `family:sketchrelations` scopes.

Task: `SW-AUTO-PIPELINE-SketchRelations`, owner Codex, under the parent-owned In Progress `SW-AUTO-PIPELINE` programme.
Base: PR #657 at `86073ce86a36dc50adfc8b1dd278d0114c0eb061`.
Delivery: [PR #662](https://github.com/TryUniCAD/Kit/pull/662).
The parent retains live resource ownership and register updates.
No application was started, attached or queried. No guard, ledger, supervisor or shared planning was changed.

`Cases.json` supplies exact qualification cases to the existing catalogue pipeline.
`Offline.json` records the tested source revision, recipe source pins and final process report hash.
`ProcessReport.xml` records 226 passing checks in 553.58 seconds on Python 3.14.6 and code revision `ec8a3423cd11296ee67fb4bdd0b115c0df225471`.
`CanonicalHost.xml` records two additional passing real-interop batches against exact committed LF source bytes.
The broad run began with equivalent Windows CRLF working files. The source-pin checks and additional host replay ran after LF normalization.
Both reports omit the private host name. They are process evidence, not native measurement evidence.
The final process run includes actual installed-interop compile-only preflight for all 16 cases, mode selection/refusal, tampered program refusal and existing sketch/registry compatibility.
The tests use the shared complete-suite discovery and merge-queue execution path.

Official API facts used by the independent implementation:

- [AddRelation](https://help.solidworks.com/2022/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchRelationManager~AddRelation.html) requires an active sketch and returns the created relation
- [Constraint vocabulary](https://help.solidworks.com/2021/English/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swConstraintType_e.html) supplies the relation enum values
- [Evaluate2](https://help.solidworks.com/2024/english/api/sldworksapi/solidworks.interop.sldworks~solidworks.interop.sldworks.icurve~evaluate2.html) supplies positions and derivatives
- [GetEndParams](https://help.solidworks.com/2014/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ICurve~GetEndParams.html) supplies valid endpoint parameters

Confidence: API signatures and compile-only preflight are confirmed by the installed compiler; authored and reopened solver outcomes are partial and unmeasured.
No file-format grammar, decoder rule, production writer, vendor-loadability or application-usability claim follows from this evidence.
The first offline compiler failure was the unavailable `IFace2.GetVertices` call. The correction enumerates face-edge endpoints.
A subsequent negative process check found a missing-field `KeyError` rather than the intended diagnostic; the verifier now rejects incomplete measurements explicitly.

See the [change entry](../../../../Documentation/Changes/Research/Builders/SolidWorksRelationCapture.md) and [fixture closure gotcha](../../../../Documentation/Gotchas/Research/Authoring/RelationFixtureConstraintState.md).
