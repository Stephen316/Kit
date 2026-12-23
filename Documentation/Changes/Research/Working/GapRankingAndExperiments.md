# Rank part gaps and choose experiments

A finished working-file run now ranks every unresolved part fact and
writes `GapRanking.json` beside `Results.txt`. A separate command turns
that ranking into experiment decisions and planner inputs. Neither step
launches SOLIDWORKS, reserves a case or authorizes capture.

## Use

Run the existing entry point. The text summary lists the highest gaps.

```sh
python -B re/automation/InferenceGrid/Authoring/RunSolidWorks.py --config Runner.json PART_OR_FOLDER
```

Then choose experiments from the finished run directory.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/RankGaps.py --run RUN --output NEW_DIRECTORY
```

Without exposure history every executable case is held. Supply it as described
in [GapExposureHistory](GapExposureHistory.md), or add `--exposure-unchecked`
for an offline preview.
Pass each earlier `Selection.json` with `--reserved` to exclude its cases.
Pass an earlier `Ranking.json` with `--baseline` to compare the same
original files after a reader change. Exit `0` names a next action. Exit
`3` means no automatic action exists. Exit `1` refuses the evidence.

## Ranking

Facts are grouped by stage, normalized reason and typed owner. Four
categories stay separate. `format` is missing CAD knowledge.
`tool_fault` is an exception inside Kit. `infrastructure` is a host or
input problem. `housekeeping` is a folder record without design intent.

Within a category the order is distinct designs, blocked downstream
features, distinct file hashes, then confidence of the owner. A design is
the feature and sketch structure without names or dimensions. Repeat
saves and dimension edits therefore share one design. Similar unrelated
parts can also merge, which understates independence. Every group links
its original source hashes and evidence.

## Decisions

| Decision | Meaning |
| --- | --- |
| `retained_controls` | Matched archives and healthy measurements still match their receipt |
| `executable` | A probe and a disjoint holdout passed the authoring planner |
| `incomplete_controls` | The recipe lacks a driving edit or a unit change |
| `irrelevant_contrast` | No edit varies the fact, or every edit belongs to another feature |
| `design_decision` | Several recipes fit and a typed field must choose |
| `identify_class` | The record class is unknown |
| `missing_primitive` | No reviewed recipe builds this feature |
| `reserved_holdout` | The family is reserved and cannot train a rule |
| `investigate_reader` | The reader or loader must be traced first |
| `repair_tool` | The fault must be fixed before the gap is known |
| `reserved_evidence` | Only reserved parts show the gap, so an independent part is needed |

Probe and holdout cases are written to separate files. The native owner
still performs exposure, guard, snapshot and allowance checks.

## Comparison

A comparison needs identical source files and grouping rules with no
unavailable part. A part gets no credit when a feature disappears, the
strict read regresses, less content is read or a new fault appears. The same stop with another
reason counts as `moved`, not `closed`. Closed gaps are reader changes
only and do not qualify a rule.

## Verification

[Evidence](../../../../re/automation/Acceptance/GapRanking/Evidence.json)
records the historical revisions and counts for the original ranking rules,
not counts under later rules. See [record associations](HonestPlaneAndSketchGaps.md)
for the later non-reserved cohort and its limitations. `CheckGaps.py` runs the command as a
separate process against a finished run and against damaged, interrupted
and reduced copies.

```sh
python -B re/automation/InferenceGrid/Authoring/Independent/CheckGaps.py --run RUN --output NEW_DIRECTORY
```

The checked corpus includes the reserved V8 project. Its counts set
priority only. Do not use those files as training controls. No native
capture, Windows supervisor run, rule qualification or CAD acceptance was
performed. See [mixed reader revisions](../../../Gotchas/Research/Readers/Working/RelationshipReaderRevision.md).
