# Chamfer semantic probe preparation

Task: `A08c-ChamferSemanticControls`
Owner: Codex `/root/chamfer_semantics`
Scope: bounded research case preparation; no native execution or decoder promotion
Dependencies: A08c-ChamferQualification, compiler/native capture extensions and a parent-coordinated exclusive desktop window
Delivery: [PR #500](https://github.com/TryUniCAD/Kit/pull/500), stacked on PR #499
Exit: executable reviewed cases, retained healthy controls, exact-source author/edit/restore/reopen receipts, deterministic held-out comparison and loader-backed mode evidence

## State

Preparation is incomplete for native execution. [ProbePlan.json](ProbePlan.json) records eleven ordered slots. The two bracketing 45-degree controls use the existing reviewed recipe. Nine alternate-angle/mode slots explicitly have `automation_case: null` and `blocked_capture_extension`. They must never be passed to a native runner as if executable.

The plan keeps the original 40 by 20 by 10 mm semantic block edge. The training cases distinguish 30- and 60-degree authored angles, distance changes, two unequal distances and equal-distance intent. The held-out split reserves 37.5 degrees, independent distances and an inch-display copy. Do not use the held-out results to fit the initial rule. Keep the existing sixteen captures unchanged.

## Demonstrated mismatch

The retained `CatalogueDecoderProofFinal20261205/Inputs.json` contains sixteen chamfer observations: native type 1, equal_distance false, angle pi/4, eight distinct distance values and edit/inch copies. Its SHA-256 is `2478e350e8184b476c0daa85c3f0285f283c9aff9ebbc2ad4e05881f89781497`.

The retained `Candidate/22.json` has SHA-256 `571428660a4f9506d86c045c12912f4525370baa1f719aa9716c07c7798f318a`. Its D2 parameter already preserves native radians 0.7853981633974483, display angle 45 degrees and scalar provenance offset 18310 in Contents/Config-0-ResolvedFeatures. The projected ChamferFeature instead has mode equal_distance and angle null.

The current decoder maps generic name-record family_code 1 to equal_distance. That implication is refuted by these native observations. Replacing it with an unconditional angle-distance mapping is not proven. The recorded archive header is not the native API enumeration.

The vendor [swChamferType_e reference](https://help.solidworks.com/2025/English/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swChamferType_e.html?format=P&value=) documents angle-distance 1, distance-distance 2 and equal-distance flag 16, with bitwise combination permitted. The [InsertFeatureChamfer reference](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertFeatureChamfer.html) describes argument roles. This API knowledge is confirmed as API vocabulary; it does not locate the serialized mode field.

## Missing automation capabilities

Before making the nine blocked cases executable, extend each real boundary together:

1. Add exact written alternate-angle/mode recipe identities and reviewed descriptors. Bind angle and second distance explicitly; preserve the fixed-45 recipe and its source hash.
2. Extend RecipeProgram and ConfiguredCapture parameter roster checks. Reject out-of-domain angles and distances before any native process starts.
3. Extend ChamferProgram.CheckChamferProgram and the typed InsertFeatureChamfer invocation. Verify equal-distance flag combinations against the installed API with readback rather than assuming a returned Type.
4. Extend ProgramEdit and BindingValue for authored angle and second distance. Require independent edits, restoration and fresh-process reopen.
5. Extend CheckChamfer to compare the requested native type, equal-distance state, angle, both distances and semantic selected edge. Do not check only volume.
6. Extend ExpectedChamfer material moments beyond equal-leg removal. Establish API side orientation from the selected edge and measured center of mass; do not fit a sign or swap on a case-by-case basis.
7. Make the corpus controller ingest every archive, native readback and separate receipt. Run deterministic comparison/inference after the controls pass. Keep unresolved fields unqualified.
8. Recover Chamfer_c loader/parameter authority and test the resulting interpretation on the reserved held-out split.

No new capture runtime is supplied by this preparation. No native command was executed. No measured native acceptance is claimed.

## Capture protocol

The parent coordinates the exclusive host lease. Use a fresh source-pinned campaign output directory and the existing owned process lifecycle. Author and independently reopen each case; retain original, edited, restored and reopened files with hashes and receipts. Measure a control before and after the batch. A failed control invalidates every candidate result in that bracket.

Record body count, volume, center of mass, bounds, feature tree, native chamfer Type/EqualDistance, angle, both distances, selected endpoints and parameter bindings. Preserve nulls and rejected cases. Loader evidence plus deterministic held-out agreement is required before changing production semantics.
