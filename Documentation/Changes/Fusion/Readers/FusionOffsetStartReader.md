# Strict reading of circular offset-start extrusions

## Behavior

The default Fusion SDK reader and `kit decode` now accept a bounded offset-start extrusion family.
The source must contain one identity-placed XY sketch with one unconstrained full circle, followed by one untapered NewBody extrusion with positive, unequal two-sided distance controls.
The native start definition must be ProfilePlane or the explicit OffsetStart type.
Positive, negative and zero start offsets retain a distinct owned `ProfileOffset` parameter.

The neutral `DistanceExtrude` definition references the first distance, second distance, start offset and both taper parameters separately.
All five parameters preserve their native role names, expressions, values and feature owner.
Lengths are millimeters and angles are radians.
The existing distance evaluator obtains the lower station as `offset - second` and upper station as `offset + first`.

Admission still requires complete reciprocal parameter ownership, unique allocation IDs, the original feature/component/body joins, current journal geometry, saved snapshot geometry, topology labels and native mass-cache agreement.
An offset scalar alone does not supply identity or qualify a solid.
The shared parameter binding validator moved into its own module without changing its existing contract.

## Usage

```python
from convert import open_document

Document = open_document("OffsetCylinder.f3d")
Definition = Document.feature_timeline[-1].definition
Offset = next(Parameter for Parameter in Document.parameters
              if Parameter.id == Definition.StartOffsetId)
print(Offset.value.value)
```

```sh
kit decode OffsetCylinder.f3d --output OffsetInspection.json
```

The command returns a neutral development report with `partial: false`.
The SDK document retains `fusion.read_only: true`.
In-memory typed JSON serialization remains available; native writing, interchange-file publication and `kit convert` remain guarded for this inspection-only family.
This reader extension does not qualify editable target conversion or a new writer route.

## Verification and remaining limits

The [qualification package](../../../../re/Fusion/OffsetAdmission20261127/README.md) pins the native input groups from [PR #395](https://github.com/TryUniCAD/Kit/pull/395).
The first deterministic candidate is `23be702fd32d3092d98974c725bcc9d3b95fe0ee`; its final binding decomposition is `7ce58d3962f89c5c184e1fd993126e4927f9d73d`.
The first background replay strictly read 109 of 139 native archives and retained 30 XZ/YZ placement refusals, with zero reader errors.
All 1,447 scope, owned-role, geometry and receipt comparisons passed against independently recorded native measurements.
Research output keeps its separate `kit.research_read_status: unqualified` marker.
The final pinned replay repeats those counts and comparisons; all sixteen prior circular-span controls retain identical neutral-document hashes against the fresh-main baseline.
The package retains both replays and the prior-corpus comparison with their documents and receipts.

SDK and CLI integration coverage uses fifteen measured baseline/edit/holdout controls.
Real encoded corruption cases cover start type, missing or aliased references, owners, reciprocal links, allocator IDs, units, role names, value copies, nonfinite values, taper, snapshot planes and labels.
Additional process checks preserve the CLI's no-output-on-refusal behavior and existing destination bytes during refused writes.
These cases join the existing shared test suite and merge-queue planner; no separate runner or unit tests were added.
The large-PR local integration run at `e1bd1b2a5dada493309f5b94e0f2a8b4561d4f30` passes all 64 cases: 52 new SDK/CLI/archive checks and twelve existing read-only export guards.
Its JUnit report and initial fixture repairs are retained in the qualification package.
See the [offset-label witness gotcha](../../../Gotchas/Conversion/Fusion/Testing/OffsetStartLabelWitnesses.md) and [nonfinite-fixture gotcha](../../../Gotchas/Conversion/Fusion/Testing/NonfiniteEntityFixtures.md).
Current-head hosted checks and configured approval remain required.

XZ/YZ and other placed frames, tapered offset starts, one-sided offset starts, modifying operations, general profiles, constraints and editable target acceptance remain outside this scope.
Same-generator parameter holdouts do not establish independent generator-lineage coverage or a broader vendor-version promise.

## Queue integration repair

The 2026-11-28 repair moves the existing reader entries in the backlog and automation register beside the earlier reader work. PR #395 and this reader had inserted independent sections at the same positions. The entries retain their stable IDs and links; the source campaign remains a separate delivery. The [shared-register queue gotcha](../../../Gotchas/Git/Queues/SharedRegisterInsertions.md) describes this failure mode. Main itself was conflict-free; the observed PR #395 candidate `2df599a77d33a9c994855766f4471d88539bf394` exposed the two register conflicts. The repair does not import the unmerged source campaign or change production readers, tests or native evidence.

The zero-offset refusal described by PR #395 applies to its frozen reader `91a73de348894a5791a51b977cd6fe0fe677a617`; this bounded SDK reader admits those qualified XY source semantics. Configured approval, fresh PR CI and merge-group acceptance remain separate requirements. Planning links and generated views are refreshed; remote project synchronization remains pending because project read access is unavailable.

The repaired tree combines cleanly with that exact candidate, which subsequently became main as `2df599a77d33a9c994855766f4471d88539bf394`. The branch integrates it only after its verified merge. The complete predecessor campaign sections survive unchanged; SDK/CLI source, conversion integration cases and the sealed reader evidence remain byte-identical to reader head `27cf985620fe79b3d1b6642e77029935b57ce1b6`.

The [principal-frame extension](FusionPrincipalOffsetReader.md) records the separately qualified XZ and YZ source slice and its unchanged inspection-only boundary.

Queue candidate `5d13419f2a4cc394ef91118010f543382a32f53e` retained the
partial outcome for the legacy negative-offset control but changed its exact
strict-refusal diagnostic. The unsupported-family branch now reuses the
existing profileLocaltionType field refusal. The admitted family, malformed
input guards and pinned corpus baseline are unchanged. A real reader-process
case binds the exact rejection and partial/unverified receipt. All 53 selected
reader-process, public SDK, CLI and malformed-archive integration cases passed
in 100.48 seconds. Black, steering, Pyright and Mypy pass. The full 714-asset
census and native queue acceptance remain pending on the fresh candidate.
See the [corpus diagnostic gotcha](../../../Gotchas/Conversion/Fusion/Corpus/OffsetRefusalDiagnostics.md).
