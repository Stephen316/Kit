# Proposed measurement definitions

These are offline research proposals, not measurements, CAD output, vendor qualification or acceptance. Definitions and their tolerances are **unverified**. The extractor reads revised drafts, not historical versions. It recognizes explicit point, sheet-space difference, body count and diagnostic patterns, including the phase-bound structured custom-feature body count. It merges manually interpreted appearance-family geometry checks in `Normalised/appearance.json`. Each normalised definition points to a draft observation; the file also hashes all draft passages used to bind values, phases and tolerances. Extraction fails if a hashed passage changes. Reopened appearance values refer to the saved baseline; recomputed and restored checks use saved tolerances. The edited appearance check is the requested new driver value, before claiming a successful rebuild.

Coverage remains incomplete: 44 of 325 scopes contain 365 checks, and only the ten appearance scopes have checks in all five phases. Even these checks omit scope-specific presentation, identities and diagnostics. `Gaps.json` retains pointers and reasons for narrative and reviewer requirements, including partially extracted observations and family metadata definitions. Reviewer Markdown reports are not parsed. No gap proves the draft lacks a measurement. Do not treat a passing subset as a complete recipe comparison.

## Survey of draft shapes

A `jq` survey found all five lifecycle fields are arrays of prose strings. Sixteen scope entries have `measurement_definitions` arrays: 141 objects with `quantity`, `unit`, `tolerance` and `expected`, 53 also having `tolerance_note`. Eight expected values and tolerances are numeric; 125 expected values are strings with numeric tolerance, and eight pairs are strings. The properties family's `_meta.measurement_definitions` is a map of nine scope IDs to arrays of 28 objects with `quantity`, `units`, `definition` and `tolerance`. Family `_meta.notes` can also carry shared definitions. Prose can combine quantities, phases, controls, examples, source comparisons and tolerances, so a field cannot be bound to an arbitrary case or phase just because it contains a number.

Current family counts are `scopes with checks / total scopes: definitions`: advancedmate 7/7:11; annotation 12/12:24; appearance 10/10:290; custom 8/8:32; structure 7/7:8. All other families have zero checks: assembly 0/9, assemblyfeatures 0/10, assemblypattern 0/7, assemblyrefs 0/7, assemblyrepresentation 0/7, baseview 0/7, configuration 0/10, cutlist 0/6, document 0/8, drawing 0/10, extended 0/11, interchange 0/16, mbd 0/10, mechanicalmate 0/8, mesh 0/10, mold 0/8, motion 0/12, properties 0/9, routing 0/15, scantothree 0/5, selection 0/8, simulation 0/16, standardmate 0/8, state 0/8, strictdata 0/10, structure is listed above, symbols 0/9, tables 0/10, viewderived 0/9, viewdisplay 0/9 and weldment 0/9.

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
