# Primary extrusion dimension consumption

Task `A04-ExtrusionPrimaryConsumption`; owner Codex `/root/fix_native_depth_mismatches`, branch `codex/native-depth-mismatch`.
Dependencies: accepted native catalogue bundles, PR #471 evidence binding and the existing public reader.
Scope: consume the existing primary dimension consistently for the extrusion scalar and native depth copies.
Delivery: [PR #472](https://github.com/TryUniCAD/Kit/pull/472), source commit `0c6220ceab98a16915af35cd7ea71af5864413c4`. Exit: pinned worker replay and public-reader regression evidence, current PR CI and configured approval. No native oracle ownership is claimed.

## Confirmed source defect

`Semantic` labels one selected dimension with the semantic kind but `ParseDimension` already classifies every distance as `length`. Consequently `DimensionValue(..., "length")` returns the first XML entry, ignoring the selection policy. The repair selects `Primary` from the already bound length dimensions in `DecodeExtrude`, then uses that exact dimension for both the operation scalar and its depth-copy provenance. It leaves every source parameter intact.

The report-pinned offset-start XZ witness lists D19=5 mm before D1=10 mm in XML, although their native scalar positions are 15772 and 13928 respectively. The thin-wall baseline lists D5=2 mm before D1=10 mm, at positions 13582 and 11690. The two-direction YZ witness lists D2=3.5 mm before D1=10 mm, at positions 15669 and 13928. These source-local positions describe the observations; none is a new reader constant.

The [fixture manifest](../Fixtures/ExtrusionPrimary/Manifest.json) pins four real source archives and their native comparison, bundle, accepted capture and report hashes. Research and test fixtures are not writer inputs.

## Deterministic measurement

The [replay summary](ReplaySummary.json) records the stable SDK and binding-automation source fingerprints, replay-tool hash and all baseline/new result hashes. The SDK fingerprint covers sorted relative Python paths and content digests under `src`; automation is measured separately under `re/automation` in the binding checkout. Both were checked before and after the replay.

The actual research `DecodeWorker` runs in a fresh process for each accepted bundle, with `convert` loaded from this checkout. It opens each archive twice through the public SDK and checks deterministic neutral JSON. Sessions are copied to a new output directory; the baseline, live native runtime and original content store are untouched. Bound native measurements, capture/bundle/report identities and all nondepth comparisons must remain identical.

Replay: 24 bundles, 223 archives, 96 primary-depth comparisons. Before: 72 matches and 24 mismatches. After: 96 matches and zero mismatches. Name comparisons retain 6011 matches and 223 missing observations. Every archive remains unresolved and retains `portable_complete=false` and `native_acceptance=not_established`. Native controls are the healthy controls already bound into the accepted capture reports; this repair performs no new vendor run.

Public-reader regression and existing first-boss controls: eight passed. The first local invocation resolved the installed workspace SDK and failed; the corrected run set `PYTHONPATH` to this isolated checkout's `src` and passed all eight cases.

Reproduce with the pinned Python environment:

```powershell
python re/solidworks/DepthPrimary/Replay.py --binding-root <evidence-binding-checkout> --baseline <its-source-bound-replay> --output <unused-output-directory>
```

## Unfinished authority and acceptance

The existing `Primary` policy prefers native offsets over display copies. This repair adds no format rule and does not prove that offset order identifies direction one for every schema or feature. Native agreement on this bounded corpus is not generalization evidence for that policy.

Full typed reading rejects all 24 original witnesses at the manager suffix. Research reading with `ReadSource=True` then rejects `sk.sgSketch.FUN_4c5a0f00 val_g2` before reaching the extrusion. Extending typed ownership remains independent work. Direction, frame, start condition, wall semantics, second-direction ownership, complete inventory, geometry, edits, target output and all CAD success criteria remain required.
