# Proposed measurement definitions

These are offline research proposals, not measurements, CAD output, vendor qualification or acceptance. Definitions and their tolerances are **unverified**. The extractor reads revised drafts, not historical versions. It recognizes explicit point, sheet-space difference, body count and diagnostic patterns, including the phase-bound structured custom-feature body count. It merges manually interpreted checks and gaps from the family files in `Normalised/`. Each normalised definition points to a draft observation; its file also hashes draft passages used to bind values, phases and tolerances. Extraction fails if a hashed passage changes. Reopened appearance values refer to the saved baseline; recomputed and restored checks use saved tolerances. The edited appearance check is the requested new driver value, before claiming a successful rebuild.

Coverage remains incomplete: 325 scopes contain 5,888 checks, but 23 scopes have at least one phase without a definition. The 31 missing scope-phase pairs are recorded as unresolved in `PhaseDispositions.json`, with a hashed draft passage for each; gaps also identify partially extracted passages, family metadata and reviewer requirements. Reviewer Markdown reports are not parsed. No gap proves the draft lacks a measurement. Do not treat a passing subset as a complete recipe comparison.

## Survey of draft shapes

A `jq` survey found all five lifecycle fields are arrays of prose strings. Sixteen scope entries have `measurement_definitions` arrays: 141 objects with `quantity`, `unit`, `tolerance` and `expected`, 53 also having `tolerance_note`. Eight expected values and tolerances are numeric; 125 expected values are strings with numeric tolerance, and eight pairs are strings. The properties family's `_meta.measurement_definitions` is a map of nine scope IDs to arrays of 28 objects with `quantity`, `units`, `definition` and `tolerance`. Family `_meta.notes` can also carry shared definitions. Prose can combine quantities, phases, controls, examples, source comparisons and tolerances, so a field cannot be bound to an arbitrary case or phase just because it contains a number.

All 35 families now have checks. `Gaps.json` contains 8,569 records; multiple records can describe the same passage, and counts do not measure completeness.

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
python3 "$D/CompareObservations.py" "$D/Fixtures/construct-definitions.json" synthetic:constructs "$D/Fixtures/construct-controls.json" "$D/Fixtures/construct-pass.json" --phase edited
python3 "$D/CompareObservations.py" "$D/Fixtures/construct-definitions.json" synthetic:constructs "$D/Fixtures/construct-controls.json" "$D/Fixtures/construct-fail.json" --phase edited
python3 "$D/CompareObservations.py" "$D/Fixtures/construct-definitions.json" synthetic:constructs "$D/Fixtures/construct-other-controls.json" "$D/Fixtures/construct-other-case.json" --phase edited
```

Every applicable definition for the requested scope and phase must have exactly one matching observation; unknown IDs, absent units, unit mismatches, non-finite values, unknown scopes and phases with no executable checks are errors. A definition with `cases` requires the record's `case_id` to match one of its explicit IDs; an unknown case ID is rejected even when unconditional definitions exist. Derived-view edit, recompute and restore checks are restricted to the corresponding example 2. No unit conversion is implicit.

Absolute checks apply the tolerance componentwise. Relative checks use `abs(actual - expected) <= tolerance * abs(expected)`, including an exact-zero limit when expected is zero. `combined` adds the `absolute` and `relative` tolerance components; `max` takes their maximum instead. Exact and ordered compare JSON values (ordered requires arrays); set compares unique JSON array members without order. Exact, ordered, and set reports use `null` for numeric delta. Expressions support scalar controls, numeric constants and lists, unary signs, `+ - * /`, single comparisons, conditional expressions, and `sin`, `cos`, `tan` and `radians` calls. Trigonometric functions use radians; unsupported syntax is refused.

An expectation can name a `reference` in the observation record's `references` map; that entry must have a value and matching unit. Use separately recorded native-control or prior-checkpoint values as appropriate. The comparator does not prove their identity, independence, ordering or provenance. A report exits 0 on pass, 1 on a measurement failure, and 2 on invalid input. A passing report covers only the extracted subset: consult gaps and complete all other checks before any acceptance decision. Synthetic construct fixtures exercise the extensions; they are not CAD evidence.
