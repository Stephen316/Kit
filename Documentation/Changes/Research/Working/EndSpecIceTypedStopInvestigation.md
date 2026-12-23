# End-spec and ICE typed-stop investigation

## Status: held, research only

Neither layout is proposed for admission. The exploratory overlays below let the
pinned typed reader reach the exact **reader** stream end on all four recorded
stops, but do not independently establish the vendor body boundary. In all four
sources the affected feature is the last resolved-list root: its end is followed
by a zero-count MBS array, not a following record tag. Interpreting the zero count
as a null object tag would be a false verification. The requested following-record
gate is therefore not met. No production reader, writer, semantics, native
acceptance, or cross-version rule is claimed.

`re/automation/InferenceGrid/Authoring/Independent/EndSpecIceCandidates.py` is a
process-level **diagnostic experiment**, not an accepted or promoted grammar.
It overlays the reader only in isolated processes; it does not change the pinned
checkout. It checks source hashes and the roster's baseline records, compares all
previously successful stream outcomes and complete resolved graph fingerprints,
and keeps each class's other branches refused. The three additional tracked
non-roster parts are checked against the git index, excluded index identities and
manifest before comparison. The experiment does not use the separate relation
layout. Source build remains unknown.

## Source-bound observations

Offsets are decimal in the uncompressed `Contents/Config-0-ResolvedFeatures`
stream. The reader's cursor boundaries are observations under the overlay, not
independent native-loader traces. Every row below formed the corresponding
hypothesis; no other source formed either hypothesis.

| Source and SHA-256 | Stop / observation | Candidate body end | Enclosing feature end / MBS array / stream end |
| --- | --- | ---: | --- |
| `re/solidworks/Fixtures/ExtrusionPrimary/OffsetStart.SLDPRT` `984cca8b11b5259bb5e76b4e72256624803939c43cdfaae66007346c692fa3d0` | type 5 at 15059; object class-reference at 15063, child ends 16806; signed i32 1 | 16810 | 16842 / 16842–16846, count 0 / 16846 |
| `re/automation/Acceptance/DepthCache/Inputs/OffsetCancellation.SLDPRT` `a4f45fe99d0352cd046550db97b2156a92579f5eedb8accb01b123fd77a4e38b` | type 5 at 15371; object class-reference at 15375, child ends 17118; signed i32 0 | 17122 | 17154 / 17154–17158, count 0 / 17158 |
| `re/solidworks/v2026/corpus/light-counts/TwoLights.SLDPRT` `287f64869f8d037ebf3c92712453440e3f162beb6d1ac9226afd215d965b7dba` | `moICE_c` definition at 13259; nonempty `f548` selects a `moCompSolidBody_c` definition at 13497 | 14624 | 14624 / 14624–14628, count 0 / 14628 |
| `re/solidworks/v2026/corpus/light-counts/OneLights.SLDPRT` `b2772eebfd9f11038f72c76fe3a6ace4b9cd45373425f75921be45174943edb7` | same candidate positions as TwoLights, different object-map indices | 14624 | 14624 / 14624–14628, count 0 / 14628 |

The type-5 experiment replaces only the explicit refusal with a typed display
object and a signed 32-bit direction. This agrees with the separately bounded
[older-loader and offset-owner evidence](../../../../re/solidworks/records/OffsetStartOwnership.md),
which does not prove these sources' application build. Both values 0 and 1 occur,
but two sources are weak evidence. Their next bytes are enclosing `moEndSpec_c`
and `moExtrusion_c` scalars, not an immediately following tag.

The ICE experiment applies the existing extrusion body and inherited virtual
slots, then enables a class-bounded nonempty `f548` array and existing research
`moCompSolidBody_c` and three-integer surface-ID bodies. Without those
prerequisites, the experiment moves the refusal successively to virtual slot
`0x4b8`, `has_f548`, the solid-body child, and the surface-ID child. The two
sources have one recorded conservative design. Existing
[serializer observations](../../../../re/solidworks/records/Serialize.md) support
shared historical slot 5, while [VersionedRuns](../../../../re/solidworks/records/VersionedRuns.md)
warns against the refuted apparent ICE generation gate. Neither proves all
inherited virtual slots or the present source build.

The remaining non-reserved roster and indexed sources were **not** used to form
these hypotheses; they are regression observations, not independent validation.
Already successful ordinary `moFromEndSpec_c` type-zero and `moExtrusion_c`
reads provide comparisons. For example, the previously successful
`re/NativePlacement2026/Cases/solidworks-021/control-after.SLDPRT` (SHA-256
`001fcd42ec7e0d181cd3c43c0d52158ed83972678004c4de9cf13f8d85539826`)
reads its type-zero `moFromEndSpec_c` at 11380–11405 and its extrusion through
11437 with an identical complete graph fingerprint. The baseline reader does not
successfully read an ICE body, so no same-class ICE baseline success is asserted.

## Smallest missing capture

Capture, outside this offline task, a source-pinned pair for each class whose
relevant feature is followed in the same resolved list by a different, already
supported non-null feature; record the native application build, the feature
ordering and one-factor type-5 direction or ICE design change. Retain the full
uncompressed stream plus a loader cursor/object-map trace spanning the affected
body end, its parent scalar tails, the next actual object tag and the stream end.
The trace must independently establish the end and dispatch decisions rather than
merely demonstrate that the exploratory reader consumes the bytes. Then replay
those newly authorized non-reserved sources and retain independent comparisons;
held-out qualification remains a separate gate.

## Safety of the roster and verification

The acceptance roster contains four paths with `holdout` in their names although
they were not filtered by its recorded manifest-based policy. An initial
corpus replay was stopped after this was discovered. It retained no per-source
progress, so it is **unknown** whether it read any of those paths; none of its
results was used. The diagnostic now rejects all task-prohibited path names
before opening sources, checks resolved paths and rejects indexed duplicates of
excluded paths. The [gotcha](../../../Gotchas/Conversion/Solidworks/Research/TypedStopRosterCanContainHoldoutNamedSources.md)
records the mismatch. The task also prohibits unregistered renamed copies whose
status cannot be identified in advance; none were knowingly supplied.

Verification output is recorded below after the filtered process completes.

Recorded row integrity was checked independently with:

```sh
/tmp/py314/bin/python -B - <<'PY'
import sys, json, gzip
sys.path.insert(0, 're/automation/InferenceGrid/Authoring/Independent')
import TypedStops
n = 0
with gzip.open('re/automation/Acceptance/TypedStops/Records.jsonl.gz', 'rt') as stream:
    for line in stream:
        row = json.loads(line)
        assert row['record_sha256'] == TypedStops.digest(TypedStops.encode(
            {k: v for k, v in row.items() if k != 'record_sha256'}))
        n += 1
print('record checksums verified:', n)
PY
```

Output: `record checksums verified: 288`.

Filtered process replay:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/EndSpecIceCandidates.py \
  --reader /tmp/reader753 --jobs 8 --output /tmp/endspec/filtered.json
```

Its summary output was:

```json
{"additional_indexed_paths": 3, "excluded_roster_paths": 4, "paths": 293, "previously_successful_streams": 1135, "status_transitions": 4, "successful_graphs_compared": 268, "target_paths": 4, "targets_completed": 4}
```

It also emitted the four source-bound traces summarized above. All 1,135 prior
successful stream status/boundary results were unchanged, and all 268 previously
successful resolved graph fingerprints matched. The other stream readers were
not modified; their in-memory graphs were not fingerprinted. The four changes in
source status were exactly the targeted first-stop cases. This is regression
coverage, not a successful following-record gate or independent validation.
The pinned reader was clean both before and after the run.
