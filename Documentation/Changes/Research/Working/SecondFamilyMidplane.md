# Retained midplane experiment

A bounded, research-only candidate reads a midplane join's end condition and
owned total depth. `SecondFamilyMidplane.py` delegates to the existing typed
`BossMidplaneDepth` rule, requires one join and generation 19000, and refuses
other end modes. It was frozen in commit
`b8d4ef5592cf40c41f3843efed57af61b301f422`; its SHA-256 is
`8090343a5f969c9d7f8405d3a3e38b9fe74befbb4760ec8c7a63d0170fea9b49`.
That commit id belongs to the original research branch; the hash identifies the
rule after patch delivery. The evaluations were later regenerated to pin every
repository module the rule loads, with the producing script pinned separately. The rule file and all result rows were unchanged.
The reader revision is `1a79a30326a9d241f4a913b9d3ac23ccf77114a8`.
This is not a new public reader or a writer.

## Inventory and split

The following inventory concerns retained Git inputs, not native captures
mentioned only in remote audit summaries. P05, revolve holdouts and the
reserved V8/hidden canaries were not examined.

| Family and Git location | Archives and measurement source | Controls | Independent lineages and split |
| --- | --- | --- | --- |
| Midplane, `CatalogueEndModes/Fixtures` | Four parts; `Evidence.json` records native end/depth and binds report/bundle hashes | 10 mm baseline, inch and inclined; 7.35 mm in a second report | Two documented independent reports: first three training; second disclosed fixture validation |
| Midplane, `CatalogueResident20261203/WorkflowEvidence.tar.xz` | Eight parts and native `measurements.json` and `receipt.json` in a retained capture attempt | Repeat, unit, depth, width, height and basis edits | One additional attempt, relationship to the report lineages not established; five samples supplemental regression **after** validation |
| Offset start / thin / two-direction, same tar and `Fixtures/ExtrusionPrimary` | Ten parts per family in the tar, with measurement and receipt; single additional fixture per family, plus an inch fixture | Repeat, units, parameter edits and basis; two-direction also reverses direction | One retained tar attempt per family; no disjoint measured split established |
| Up-to-plane, same tar and `EarlierRejectedEvidence.tar.xz` | Seven parts and measurement/receipt per inspected attempt | Repeat, units, diameter and plane-position edits | Multiple attempts but one is explicitly rejected; no accepted independent split established |
| Circle sketch, `PairedCaptures/P02` | Five parts and native `measurements.json`/receipt | Repeat, inch, diameter edit, basis | One disclosed capture lineage; no independent measured split found |
| Rectangle sketch, `PairedCaptures/P01` and workflow tar | Six parts with measurements in each location | Repeat, units, width/height and basis | Multiple attempts; excluded as the plain rectangular control family |
| Fillet, shell, chamfer, hole, mirror, move, scale, `Acceptance/Catalogue*` | Native audit and case summaries exist; original capture stores are not established as retained alongside these summaries in Git | Published summaries describe controls, but hashes alone are not archive/measurement pairs | No usable disjoint split established from the inspected Git artifacts |
| Saved polygon and edits, `SavedEdit20261207`, `measurements/2026/SerialTen20261203` | Eight part/measurement pairs; serial runs retain tarred source, edited controls and measurements | Depth edits, native-built controls; related seven-line profile | Related edit campaign; no unrelated measured profile lineage established |
| Curves, `v2026/corpus/curves-discovery` | One annulus part; no matching native measurement sidecar established | No repeat/unit/edit pair established | No disjoint measured split established |
| Polygons and reverse, `DecodedPromotion20261127` | Source, result and measured cold parity files plus forward/reverse examples | Geometric shapes and direction; already studied | Existing disclosed research; no independent native edit/repeat split established here |
| `WriterResearch` | Research code and notes, no tracked `.SLDPRT` found there | Vary by external capture | No Git archive/measurement split established |

The table is an inventory of the inspected candidates, not a claim that the
repository has no other usable capture. The report hashes and values for the
second midplane lineage were already published: the validation is disjoint,
but **not blind**. The full second report and bundle are not in Git; the
committed fixture summary is the measurement source used here.

## Observation and limits

The original starting part is the midplane baseline fixture. The first three
fixtures matched their native end condition and total depth (six comparisons).
The frozen candidate then matched both values for the independently captured
7.35 mm fixture once. A replay of the original part returned identical typed
results. P03 blind, repeat and depth-edit regression measurements all matched;
the midplane candidate refused the blind control. Treating half the midplane
depth as the authored total was also rejected.

The additional retained tar was discovered after validation. Its baseline,
repeat, inch, width edit and depth edit yielded ten matching comparisons.
`EditDifferentials.NumericMatches` found one matching double in the typed
length-parameter record: 0.01 m in repeat, unit and width controls and 0.016 m
in the depth edit. The typed owner follows `moExtrusion_c` / `moEndSpec_c`
`f818.f18` to the live `moLengthParameter_c.f58` scalar, while `f0c` identifies
end mode 6. Seven equal-depth byte sequences appear in the baseline resolved
stream, so a numerical hit alone does not establish ownership. These controls
were analyzed **after** validation, not as a pre-registered blind experiment.

[The evaluation files](../../../../re/automation/Acceptance/SecondFamilyMidplane/Knowledge.json)
record source and measurement hashes, rosters, helper pins and the disclosed
ordering. They do not establish a general grammar, a writable feature, native
acceptance, or product conversion. The existing reader's P02 circle geometry
probe held with `ambiguous typed circle`; it was not called a passing regression.

To obtain blind validation, reserve an independently authored midplane capture
before inspecting its bytes or values: a fresh baseline at 9.1 mm, independent
repeat save, one depth edit to 13.7 mm, an inch-display variant and a width-only
edit, with healthy controls and fresh-process native reopen measurements of
end mode, total depth and sketch/feature identity. Seal the roster and native
measurements before applying the frozen rule; keep its lineage distinct from
all controls above.

## Reproduce

Use the pinned reader checkout with a clean tracked tree and Python 3.14.
Outputs must be a new directory inside the repository. The supplemental mode
writes additional files into that completed directory and never reruns the
validation. Each mode refuses to overwrite its evidence.

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunSecondFamilyMidplane.py --reader /tmp/reader753 --output re/automation/Acceptance/NewMidplaneExperiment
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/RunSecondFamilyMidplane.py --reader /tmp/reader753 --output re/automation/Acceptance/NewMidplaneExperiment --supplement
```

The recorded run produced 6/6 initial training, 2/2 disclosed independent
validation, 2/2 negative, 3/3 regression and 10/10 supplemental comparisons.
No SOLIDWORKS process or model provider was started.
