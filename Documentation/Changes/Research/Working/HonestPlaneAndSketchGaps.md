# Separate plane and sketch record associations from missing semantics

The gap ranker links timeline records to neutral planes and sketches only
when native identities are unique and provenance agrees. For sketches it
also requires the same sketch ID, matching record span and an unambiguous
support-plane ID. Each ranked part retains the per-record outcome and the
paths to the linked rows. A linked sketch still needs independent evidence
for entity and constraint completeness and placement. A non-principal
plane frame still needs its construction parameters. Retained record bytes
remain a separate, lower-priority gap. A unique sketch candidate with an
unverified record span or support is reported separately, not counted as a
verified association. An unlinked record remains a gap. None is called
fully represented without evidence of completeness.

The reader's `principal` flag is assigned from feature order, not a proof
of the three fixed datum identities or their transforms. An origin-class
label alone does not establish the fixed origin's identity or placement.
See [the principal-plane gotcha](../../../Gotchas/Research/Readers/Working/PrincipalPlaneFlagIsNotIdentityProof.md).

For a blank native class, the ranker checks the original source hash, calls
`ClassIdentity.identify_class` and retains its result and evidence. Only an
`identified` result labels a group. Held results remain held. The source is
parsed once per source and cached for repeated records. The resolver uses the
ranker's checkout of the SOLIDWORKS parser; the recorded reader revision is
the separately pinned decoder that produced the neutral documents. Identity
is not proof of feature semantics.

The rule hash now includes the grouping, class identity and reader-evidence
implementations. Comparisons refuse differing rule hashes; association loss
also prevents repair credit. Use `RankGaps.py --run RUN --output NEW_DIRECTORY`
for a finished run, and `--baseline OLD_RANKING` only when rules and source
roster match. `CheckGaps.py` requires a run with at least two parts, an
extrusion, and a sketch and a different plane with verifiable associations.

## Observations

The non-reserved P02 baseline B document is
`/tmp/full2/Output/e045fb6a317cc2a9812d29ad3e7622f1881d92bc31c33cc26245aec32baed8d3/document.json`.
Its `/feature_timeline/$tuple/14` and `/support_planes/$tuple/0` share native
object 2 and overlapping record spans. The support has only a synthetic
one-byte frame span, so its apparent principal frame is not proof. The
sketch at `/feature_timeline/$tuple/24` and `/sketches/$tuple/0` shares native
object 26, a record span, and support-plane ID 2; two entities and one
constraint are present, without proof of completeness. The origin-class row
`/feature_timeline/$tuple/17` has native object 5 but no linked sketch.
A blind class-identity check identifies that record as
`moOriginProfileFeature_c`, from the definition tag at offset 4619. This
confirms the native class, not that the application-fixed origin or its
placement is fully decoded. The blank-class plane at `/feature_timeline/$tuple/15` was identified as
`moRefPlane_c` by the archive class reference and its defining tag. These
are associations and labels, not native acceptance.

The non-reserved P04 edit-height document at
`/tmp/full2/Output/8d758e1ca1baa195fb95e0c5471c66634aa619c040c0120ce89651ea2e8ebb77/document.json`
has sketch object 35 at `/feature_timeline/$tuple/26` and a same-ID sketch
with a matching feature span and five entities and eight constraints. Its
support is a face-derived plane rather than a native principal-plane ID, so
this ranking records the sketch but holds its support binding. Other candidates
carry typed-object provenance rather than the matching sketch-record span and
remain unbound until their ownership can be proved.

## Offline evidence

The two finished runs were filtered before opening documents or sources:
registered holdouts and quarantine, V8, HiddenCanaries, P05 and paths
containing `revol` were excluded. Holds without documents were not ranked.
The filtered `/tmp/full2` has 46 sources (64 documents excluded); the filtered
`/tmp/ladder` has 248 documents, 242 unique sources (one document excluded).
The following are timeline records, not distinct designs or gap occurrences.

| Outcome | full2 | ladder |
| --- | ---: | ---: |
| Fully proven representation | 0 | 0 |
| Plane row linked; principal identity and placement unverified | 138 | 726 |
| Sketch and support linked; completeness and placement unverified | 45 | 228 |
| Sketch linked; support binding unverified | 11 | 0 |
| Sketch candidate; record provenance unverified | 1 | 14 |
| Origin class reported; identity and placement unverified | 46 | 230 |

All 241 and 1,198 respective records retain a separate unexplained-byte
fact. The previous rules combined the native-only and retained-byte findings
in the same group, so their occurrence counts are not record counts. On the
same filtered rosters, total gap groups changed from 41 to 47 for `full2`
and 64 to 68 for `ladder`; no unavailable part was reported. The archived
before and after rankings are at `/tmp/honestgaps-final-result/full2/` and
`/tmp/honestgaps-final-result/ladder/`. Comparing either pair was refused:
`rankings used different grouping rules`. These are not closed gaps.

Class identification identified 62 blank-class records and held 354 on
`full2`, and identified 482 and held 1,624 on `ladder`; held reasons and
tag evidence are retained per record. Ranking the filtered sets took 7.59
and 27.20 seconds respectively; the original grouping took 0.32 and 1.87
seconds in the same environment. These wall times are not a performance
guarantee. No reserved record was opened for these results.

On the two-part non-reserved process fixture, the following command passed
in 88.01 seconds:

```sh
PYTHONPATH=/tmp/reader753/src /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckGaps.py --run /tmp/honestgaps-two --output /tmp/honestgaps-check-final3
```

It refused comparisons with changed grouping rules and rejected wrong IDs,
duplicate row IDs, and duplicate native IDs for both a sketch and a separate
plane. It also refused repair credit when those associations disappeared.
Native loading, independent source inventory and CAD acceptance remain
unproven. The full reserved corpora cannot be evaluated under this brief.

The working-file run loads class identity from its configured pinned reader. A
reader that cannot be imported holds the ranking and leaves the reads intact.
