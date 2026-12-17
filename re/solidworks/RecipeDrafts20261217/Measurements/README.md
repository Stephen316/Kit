# Proposed measurement definitions

These are offline research proposals, not measurements, CAD output, vendor qualification or acceptance. Definitions and their tolerances are **unverified**. The extractor reads revised drafts, not historical versions. It recognizes explicit point, sheet-space difference, body count and diagnostic patterns, including the phase-bound structured custom-feature body count. It merges manually interpreted appearance-family geometry checks in `Normalised/appearance.json`. Each normalised definition points to a draft observation; the file also hashes all draft passages used to bind values, phases and tolerances. Extraction fails if a hashed passage changes. Reopened appearance values refer to the saved baseline; recomputed and restored checks use saved tolerances. The edited appearance check is the requested new driver value, before claiming a successful rebuild.

Coverage remains incomplete: 325 scopes contain 5,789 proposed checks, and 272 have at least one check in all five phases. This does not establish that any phase is complete. `Gaps.json` retains 6,604 records for draft narratives, structured definitions, metadata and reviewer suggestions requiring reconciliation. A source marked as represented may still contain additional unconverted requirements. No gap proves the draft lacks a measurement. Reviewer Markdown reports are not parsed. Do not treat a passing subset as a complete recipe comparison.

The 35 normalised family files bind proposed checks to hashed draft passages. Values, units, tolerances and phase assignments remain unverified and require independent review. The comparator fixtures are synthetic and exercise only their specified scope and phase.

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
python3 "$D/CompareObservations.py" "$D/Definitions.json" family:appearance:appearance "$D/Fixtures/appearance-controls.json" "$D/Fixtures/appearance-pass.json" --phase saved
python3 "$D/CompareObservations.py" "$D/Definitions.json" family:appearance:appearance "$D/Fixtures/appearance-controls.json" "$D/Fixtures/appearance-fail.json" --phase saved
```

Every definition for the requested scope and phase must have exactly one matching observation; unknown IDs, absent units, unit mismatches, non-finite values, unknown scopes and phases with no executable checks are errors. No unit conversion is implicit. Absolute checks apply the tolerance componentwise. Relative checks use `abs(actual - expected) <= tolerance * abs(expected)`, including an exact-zero limit when expected is zero. Exact and ordered compare JSON values (ordered requires arrays); set compares unique JSON array members without order. Exact, ordered, and set reports use `null` for numeric delta. Expected expressions use numeric controls, constants, lists, unary signs and `+ - * /` only; no calls, attributes or arbitrary code execute. A report exits 0 on pass, 1 on a measurement failure, and 2 on invalid input. A passing report covers only the extracted subset: consult gaps and complete all other checks before any acceptance decision.
