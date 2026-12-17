# Draft case feasibility

The requested full variation and held-out corpus cannot be produced under the stated rules from these drafts. This directory contains a partial **impossibility audit**, not a generator, a holdout reservation, or CAD evidence. It deliberately emits no alleged valid or sealed cases. The drafts remain unchanged.

For example, `family:assembly:component-instance` has just one integer control, `instance_count`, in the inclusive domain 1–7, with example values 1, 3 and 7. The only value that is neither an example, a pairwise midpoint, nor a one-step extrapolation `2a-b` of examples is 6. There cannot be two distinct held-out cases even before reserving variations. Eight distinct variations plus two disjoint held-outs also require at least ten values. `family:assembly:subassembly` has the same domain and examples. Three weldment scopes also have a numeric count fixed to an example value. See `Feasibility.json` for source pointers and proofs.

## Run

```sh
python3 re/solidworks/RecipeDrafts20261217/Cases/CheckFeasibility.py
```

`--source-revision` records a full source revision label; `--variations` sets the number of distinct variation cases assumed (default 8); `--output` selects the output path. The report includes raw input SHA-256 hashes; the revision label is supplied by the caller rather than checked against git. Output is deterministic and does not require CAD or third-party dependencies.

For each control with integer bounds, three integer examples and an explicit count/integer declaration, the audit subtracts example values, pairwise midpoints and the one-step extrapolations used in the drafts. It reports an upper bound on eligible integer values. A scope is proven blocked if any such control has none, or if its only control cannot supply two distinct held-out cases or enough distinct values for the requested variations and two disjoint held-outs. Existing draft holdout values are not used to relax these rules. Bitmasks are categorical and are not treated as numeric here.

This is **not** a complete feasibility check: it does not parse all enum or integer encodings, inter-control constraints, variation selection, prior reservations, units conversion, or native validity. Unreported scopes are not proven feasible. It does not generate invalid cases or establish independence from variations; `GenerateCases.py`, `CheckIndependence.py` and the four requested case outputs are still missing. Expanding a proposed count domain or explicitly relaxing the independence/coverage requirement is necessary before the blocked scopes can receive the requested corpus; neither change is assumed here. Freeze and reserve a genuinely independent split before any inference, as described in the [corpus playbook](../../../Playbook/GenerativeCorpus.md).
