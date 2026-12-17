# Offline draft case proposals

This research tool proposes cases from unverified SOLIDWORKS recipe drafts. It does not execute CAD, establish vendor legality, or qualify a conversion. The checked-in run covers all 325 scopes: 298 provisional case sets and 27 machine-checked blocks, with no unresolved scopes. Each block and its proof is in `Blocked.json`.

## Run

```sh
python3 re/solidworks/RecipeDrafts20261217/Cases/GenerateCases.py
python3 re/solidworks/RecipeDrafts20261217/Cases/CheckIndependence.py
```

The generator needs Python's standard library and Git. It checks the draft bytes against `--source-revision` (default `aeccd708818bce5b566d24926e7d8e5df073d6c1`). It records input hashes and `--seed` (default `20261217`). `--output-dir` selects another directory and overwrites existing outputs there. `--constraints-dir` selects constraint files; pass the same directory to the checker. A missing constraint entry uses a limited single-control fallback and can remain unresolved.

Each constraint scope specifies controls, a base, fixed settings, variation controls and source-labelled rules. Numeric rules support linear sums and differences and one comparison. Enum and boolean tests and `if ... then ...` implications are supported. Control names can contain spaces. Enum domains can contain numeric codes. JSON-text selection arrays remain text, not numeric controls. Source pointers must resolve into the matching draft scope. Constraint notes, including nonlinear relationships, remain in `Unparsed.json` and are not evaluated by the linear rule parser.

The generator sweeps controls, covers discrete values and adds valid numeric corners when they do not prevent independent held-outs. It records per-control sweep counts. An invalid case violates a bound or an isolated rule. When an isolated violation is impossible because a rule follows from bounds or another rule, the output records a machine-checked entailment proof instead. The checker verifies cases, omitted-corner conflicts, proofs, source hashes and seals.

Numeric held-out coordinates differ from every example and variation of that control, their pairwise midpoints, and one-step extrapolations `2a-b`. This is a per-coordinate rule, not a general multidimensional collinearity test. A fixed numeric coordinate therefore cannot satisfy it. Discrete held-outs use unseen feasible combinations. If all combinations allowed by discrete rules are already seen, numeric coordinates can still provide independence and `enum-limited` is true. A purely discrete scope without an unseen combination is blocked. The SHA-256 seals detect changes but do not hide held-out values.

Single integer domains target `min(8, domain size - 2)` variations. Small domains are searched for a smaller independent split when that target is impossible. The [cardinality gotcha](../../../../Documentation/Gotchas/Research/Authoring/CaseSplitCardinalityAndIndependence.md) gives an example. The generator blocks only when its recorded finite-domain proof establishes that the required split is impossible under these rules. Other search failures remain unresolved and cause the default checker to fail. Constraints and proofs do not establish native validity. In particular, nonlinear geometric and derived-count relationships in notes require separate evaluation before authoring.

## Verification

Two complete runs with the 35 constraint files produced byte-identical outputs. The default checker accepted the complete 298/27 split with zero unresolved scopes. No local test suite or CAD application was run.
