# Generate circular span distance edits

This research increment consumes a strict Fusion source and a separately persisted neutral edit, then compiles the changed distance into a complete experimental F3D archive. The ordinary SDK reads that candidate back with the requested geometry and all other neutral fields identical after replacing the candidate's source identity. The public writer, read-only markers and publication receipt requirements are unchanged.

The increment covers only the strict identity-XY, untapered single-circle journal envelope with one owned literal distance changed at a time. It covers negative one-sided, symmetric total, symmetric per side and unequal two-sided extents. A two-sided example can edit either distance while preserving its counterpart. Zero, nonfinite, sign changes, conflicts with the original source digest, and other changed neutral semantics refuse. User parameter references, offsets, tapers, arbitrary sketch frames and additional features remain outside this research increment.

## Implementation and source custody

- [EditSpan.py](EditSpan.py) prepares the requested graph from the resolved neutral circle and driver identity. The research writer reopens the original source, checks for exact correspondence with the requested JSON graph and resolves the actual reciprocal Fusion parameter and extrusion binding.
- [Geometry.py](Geometry.py) rebuilds the two editable cap planes, circular rim carriers and seam vertices at independently evaluated stations. The active history has exactly one solid-bearing state plus the root-only predecessor. The snapshot transform follows the solid's own physical topology and keeps both zero-plane sheet bodies and their records intact. Unchanged orientation and parameter intervals are valid for these complete unbounded cylinder carriers and full-circle rims. Geometry verification uses the production strict reader.
- [Records.py](Records.py) regenerates both numeric copies and the driving expression, computes the analytic area, volume, centroid and origin-frame inertia tensor, and reindexes the affected segment through the production emitter. The exact typed re-read includes both updated offset tables. It preserves unrelated typed source state, including materials, dimensional allocations, overlaid auxiliary fields and existing document IDs. The writer does not read other CAD sources or substitute donor records.
- The observed typed scenes contain no geometry linked to the edited extrusion, body or driver. The implementation preserves source-owned datum and auxiliary scene objects and explicitly refuses solid-bearing or otherwise unqualified scenes. The changed geometry makes both source PNG previews stale, so the experiment omits them. Preview generation and native presentation equivalence remain unresolved. The experiment establishes neither populated configuration handling nor arbitrary neutral-only Fusion authoring.

The archive emitter serializes the original document's unaffected **typed state** and generates each changed typed field from the edited neutral model. It does not derive unrelated authorship or design intent from the neutral request alone. The older [unchanged typed-state proof](../DecodedPromotion20261127/README.md) and [independent offset constructor](../SpanWriter20261127/README.md) exercise different cases. The [distance edit gap](../DecodedPromotion20261127/EditGap.md) records the technical basis of this increment.

## Offline evidence

The [candidate receipt](Receipt.json) binds the exact pinned SDK and source-manifest revision, Python, four generator scripts, eight source blobs and every artifact hash. Eleven attempts from the eight native sources passed a full typed re-read, public SDK comparison against the complete requested neutral graph, and analytic topology, area, volume and bounds comparisons independent from the SDK projection. Both drivers were exercised separately for each of the three two-sided controls. The original and retained holdout source cohorts share the previously published capture campaign. They do not prove an independent generation lineage.

The second process reproduced the first receipt byte for byte, including all 11 candidate F3D hashes and their 44 JSON artifact hashes. The [refusal receipt](Refusals.json) records eight negative interface probes. Earlier investigations found that the predecessor retains an ASM root and that lengthening a serialized expression repositions primary and continuation records. The implementation accounts for both findings without changing native sources.

## Reproduce

Use the repository's pinned Python 3.14 environment, set `PYTHONPATH` to the pristine SDK checkout's `src` directory and run both commands with unused outputs. The generator scripts may reside in a different checkout from the pinned SDK.

```text
python -B re/Fusion/SpanDistanceEdit/RunLadder.py SDK_CHECKOUT UNUSED_OUTPUT a0ef4d2e03122a02a0d12b3762263f86d014c913
python -B re/Fusion/SpanDistanceEdit/ProveRefusals.py SDK_CHECKOUT UNUSED_REFUSAL_JSON
```

Each candidate directory contains the generated archive, source, requested and reread neutral JSON, and `NativeExpected.json`. The latter combines the captured unchanged inventory and independently calculated expected changes. It is an expectation for new measurement, never an observation.

## Native qualification handoff

For each exact candidate hash, use the [CAD success criteria](../../../Documentation/Reference/Operations/CadSuccessCriteria.md) and [measured publication contract](https://github.com/TryUniCAD/Kit/blob/3c56f031986e5189fb43570f0ec8026f7e492974/Documentation/Changes/Fusion/Adapter/FusionMeasuredPublication.md). Use the matching cohort's healthy-before and healthy-after files from the pinned manifest. Measure initial open before rebuild, rebuild, independent live feature distance edits, restoration, both saves and a fresh reopen. Record executable build/hash, byte digests, material and appearance, literal solid-body observations, body properties, actual parameter roles and timeline, raw receipt hashes and all failed attempts. Strictly reread the saved derivatives to check persistent driving values. Obtain new controls, independent held-out sources and explicit native presentation evidence before expanding scope. This package did not run Fusion and claims no native acceptance, lossless conversion or public write qualification.

For the live probe, edit each candidate's AlongDistance to 38.125 mm, or −38.125 mm for the reversed sources, and independently edit AgainstDistance to 15.375 mm when that role is present. For each edit capture the changed and restored states, close the candidate, then fresh-open the changed and restored save bytes separately. Restore the exact candidate baseline number and expression from its NativeExpected.json, including the negative one-sided magnitude convention. Finish one driver's full edit, restore and saved derivatives before exercising the next from a fresh baseline.
