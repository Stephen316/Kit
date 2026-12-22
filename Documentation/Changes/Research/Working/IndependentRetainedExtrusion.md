# Independent retained extrusion evaluation

The frozen retained-extrusion rule did **not** make a geometry prediction for any of the 213 qualified SOLIDWORKS files in the three additional campaigns. Each strict neutral sketch contains four lines, one point and one additional non-construction `NativeGeometry` entity. The unchanged rule refuses that entity as outside its four-line rectangular profile scope. These are applicability counterexamples, not numerical counterexamples: volume, surface area and centroid were not predicted, so no geometric match, mismatch or successful held-out qualification is established. The rule remains a candidate, not validated.

| Native plane | Direction flag | Qualified files held |
| --- | --- | ---: |
| Front | Forward | 36 |
| Front | Reverse | 36 |
| Top | Forward | 36 |
| Top | Reverse | 36 |
| Right | Forward | 36 |
| Right | Reverse | 33 |

The frozen predictor hash was `4cc069e5eee118ca113f0cde7507e24e690513e257a84f7547f33ab245d063fd` before the first evaluation and remained unchanged. Every reversal, wrong-plane and ignored-depth hypothesis was attempted; none was separated because the frozen prediction was held. The evaluation records use `matched: null`, not rejection, for those cases. Two recovery and two decimal-placement salvage files lack a healthy after-control and ground-truth batch; they are explicitly excluded with reasons.

The earlier recovery and placement READMEs describe incorrect neutral placement in older readers. That known defect does not explain the present first refusal: the extra unresolved native entity does. A separate diagnostic of the current strict reads found the expected principal normal axis for all 213 files. This axis check does not prove full frame, origin, direction or centroid correctness. The unresolved entity must not be removed or assumed harmless to make this rule pass.

The new tool imports the prediction and numerical comparison from `RetainedExtrusion.py`. It checks the manifest and ground-truth artifact hashes, source hashes, completed control brackets, source-disjoint training roster and strict reader receipts, then writes one validation and one negative evaluation per campaign plus a knowledge record. Paths in each evaluation's provenance are relative to the manifest's campaign directory. It derives area only when the prediction is a single rectangular blind create. The ignored-depth competitor uses the decoded depth of that batch's control-before. The numerical comparator retains relative tolerance `1e-9` and absolute tolerance `1e-6`. Inputs without a trustworthy batch or strict result remain held or excluded, not successes.

## Reproduce

With the finished strict reads from reader revision `1a79a30326a9d241f4a913b9d3ac23ccf77114a8` in `/tmp/ladder/Output`, choose a new output directory:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/IndependentExtrusion.py \
  --reads /tmp/ladder/Output --output /tmp/independent-extrusion
```

The retained evaluations under `re/automation/Acceptance/IndependentExtrusion/` total 395,364 bytes. The process reported recovery 111 held and 2 excluded, feature ladders 33 held, and decimal placement 69 held and 2 excluded. A second process produced six byte-identical evaluation files. Replacing one copied strict document with `{}` caused exit 1 with `invalid strict read` and produced no result. No CAD application was launched.

These campaigns use different files and capture batches from the P03/P04 training controls, but the same rectangular-boss family and related API-authoring style. They were previously disclosed for other research. The decimal campaign contains six completed SOLIDWORKS 73.1 mm width variation holdouts; the other six preselected width variations belong to Fusion. This experiment establishes neither broad independence nor performance on unseen shapes, complete semantics, native conversion, edit/rebuild acceptance or production readiness.

During investigation, a short preview of the unrelated `/tmp/full2` index inadvertently exposed metadata for a reserved V8 receipt. No V8 model content was used to construct or fit the rule, and none is included in this evaluation. This exposure does not meet the reserved-holdout protocol and must be considered in any future V8 study.
