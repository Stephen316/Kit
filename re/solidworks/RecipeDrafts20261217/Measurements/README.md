# Proposed measurement definitions

These are offline research proposals, not measurements, CAD output, vendor qualification or acceptance. Definitions and their tolerances are **unverified**. The extractor reads the revised draft narratives, not historical draft versions. It recognizes only explicit patterns: three-coordinate expected points, a paired-control sheet-space difference, one explicitly stated solid body count, missing-node/reference counts, and explicitly zero rebuild-error counts. It does not infer case-specific values from example numbers or treat reviewer suggestions as facts. It indexes every draft scope, but only 34 of the 325 scopes currently have executable definitions (51 checks); the remaining 291 cannot be compared yet. `Gaps.json` retains source pointers and reasons for every narrative, including partially extracted observations and structured reviewer suggestions. Reviewer Markdown reports are not parsed automatically. A partial observation's other requirements remain gaps. The existing `body_count` quantity uses the name of the catalogue measurement program; other quantities retain the draft wording. No interpretation of a gap should be taken as evidence that the draft lacks a measurement.

Regenerate deterministically from the repository root:

```sh
python3 re/solidworks/RecipeDrafts20261217/Measurements/ExtractDefinitions.py
python3 re/solidworks/RecipeDrafts20261217/Measurements/CheckDrafts.py
```

The checker derives draft IDs as catalogue subfeatures minus IDs already in `re/automation/FeatureRecipeSpecs.json`. It requires the 15 recipe fields plus `status`, checks unique keys and coverage, existence of measured citation files, at least one holdout value unseen for the same control in every example, and an invalid case with ID and values. It checks neither claim correctness nor citation sections, native acceptance, or independence beyond that unseen-value criterion.

## Comparison

A controls JSON file is an object mapping case control names to values. An observation record has `scope_id`, `phase`, and an `observations` array; each item has the definition's `observation_id`, `unit` and `value`. Values are scalars or arrays as required by the definition. For a paired-control difference, supply the measured signed component difference in the specified common frame, not a raw anchor coordinate. For `missing_nodes_and_references`, supply the total count of missing required nodes and references. The example fixtures have `synthetic: true`; none is CAD output.

```sh
D=re/solidworks/RecipeDrafts20261217/Measurements
python3 "$D/CompareObservations.py" "$D/Definitions.json" family:advancedmate:path-mate "$D/Fixtures/path-controls.json" "$D/Fixtures/path-pass.json" --phase recomputed
python3 "$D/CompareObservations.py" "$D/Definitions.json" family:advancedmate:path-mate "$D/Fixtures/path-controls.json" "$D/Fixtures/path-fail.json" --phase recomputed
python3 "$D/CompareObservations.py" "$D/Definitions.json" family:annotation:center-mark "$D/Fixtures/annotation-controls.json" "$D/Fixtures/annotation-pass.json" --phase saved
python3 "$D/CompareObservations.py" "$D/Definitions.json" family:custom:library-feature "$D/Fixtures/custom-controls.json" "$D/Fixtures/custom-pass.json" --phase saved
```

Every definition for the requested scope and phase must have exactly one matching observation; unknown IDs, absent units, unit mismatches, non-finite values, unknown scopes and phases with no executable checks are errors. No unit conversion is implicit. Absolute checks apply the tolerance componentwise. Relative checks use `abs(actual - expected) <= tolerance * abs(expected)`, including an exact-zero limit when expected is zero. Exact and ordered compare JSON values (ordered requires arrays); set compares unique JSON array members without order. Exact, ordered, and set reports use `null` for numeric delta. Expected expressions use numeric controls, constants, lists, unary signs and `+ - * /` only; no calls, attributes or arbitrary code execute. A report exits 0 on pass, 1 on a measurement failure, and 2 on invalid input. A passing report covers only the extracted subset: consult gaps and complete all other checks before any acceptance decision.
