# Offline draft case proposals (partial)

This research tool proposes cases from unverified SOLIDWORKS recipe drafts. It does not establish vendor legality, execute CAD, or qualify a conversion. With no constraint files, the current run generates 109 provisional scopes, retains five previously proven blocks, and leaves 211 scopes unresolved.

## Run

```sh
python3 re/solidworks/RecipeDrafts20261217/Cases/GenerateCases.py
python3 re/solidworks/RecipeDrafts20261217/Cases/CheckIndependence.py --allow-partial
```

The generator needs Python's standard library and Git. It checks each draft against `--source-revision` (default `aeccd708818bce5b566d24926e7d8e5df073d6c1`). It records input hashes and `--seed` (default `20261217`). `--output-dir` selects another output directory; existing outputs there are overwritten.

The generator reads `Constraints/<family>.json` when present. `--constraints-dir` selects a different directory; pass the same directory to the checker. Missing scope entries use the original single-control numeric fallback. Constraint-file hashes join the draft hashes in every output. Each constraint scope supplies its controls, base, fixed settings, variation controls, and source-labelled expressions. Numeric expressions support sums and differences of numbers, names, and `number * name`, followed by one comparison. Enum tests compare a name with a quoted string using `==` or `!=`; boolean tests compare a name with `true` or `false` using `==`. A single `if ... then ...` implication combines two comparisons or tests. Parentheses, conjunctions, arbitrary code, and other expressions are rejected with file, scope, and expression diagnostics. Enum domains can also contain numeric codes; those codes are not numeric-expression operands.

For a constrained scope, the generator starts at the base and sweeps each selected control one at a time. It adds valid numeric-bound corners and seeks coverage of each selected enum or boolean value. It records the number of distinct one-control sweep values per control. The generated invalid cases identify each numeric bound and each isolated encoded constraint violation. The checker verifies these cases, valid corners, input hashes, seals, bounds, discrete coverage, and independence for the generated subset.

Numeric held-out coordinates must differ from every value of the same control in the examples and variations. Each coordinate must also differ from every midpoint `(a+b)/2` and one-step extrapolation `2a-b` of two distinct seen values. The rule applies per coordinate, not as a general multidimensional collinearity test. Therefore, a numeric control fixed at its base cannot satisfy this rule. Enum and boolean held-outs use a combination unseen in the examples and variations. When every combination is already seen, `enum-limited` is true; a purely discrete scope then has no independent held-out point. Each held-out scope and the entire held-out document have SHA-256 seals over canonical UTF-8 JSON. The seals detect changes but do not hide the held-out values.

The requested single-integer sweep count is `min(8, domain size - 2)`, reserving two held-outs. A small domain is not blocked solely because it has fewer than ten values. The count and the midpoint rule can nevertheless be incompatible even when a smaller independent split exists; see [the cardinality gotcha](../../../../Documentation/Gotchas/Research/CaseSplitCardinalityAndIndependence.md). Search is bounded, not an impossibility proof. When it cannot find a required split, sweep, or isolated violation, the scope remains unresolved. Encoded constraints do not replace unencoded draft prose or native verification. `Unparsed.json` retains the remaining notes and search diagnostics. The default checker exits unsuccessfully while unresolved scopes remain.

## Synthetic fixture and evidence

The files under `Fixtures/Constraints/` contain synthetic rules and types, not claims about the drafts. They exercise two numeric controls, spaced control names, linear arithmetic, implication, enum and boolean coverage, an unseen combination, and an `enum-limited` case:

```sh
python3 re/solidworks/RecipeDrafts20261217/Cases/GenerateCases.py --constraints-dir re/solidworks/RecipeDrafts20261217/Cases/Fixtures/Constraints --output-dir /tmp/recipe-cases
python3 re/solidworks/RecipeDrafts20261217/Cases/CheckIndependence.py --constraints-dir re/solidworks/RecipeDrafts20261217/Cases/Fixtures/Constraints --input-dir /tmp/recipe-cases --allow-partial
```

Two runs without constraints and two runs with the fixture produced byte-identical output directories. The partial checker passed for 109 provisional scopes without constraints and 113 with the fixture. A fixture expression containing parentheses was rejected with its file, scope, and expression in the diagnostic. No local test suite or CAD execution was run.
