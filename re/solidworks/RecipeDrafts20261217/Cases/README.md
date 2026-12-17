# Offline draft case proposals (partial)

This research tool does **not** yet generate the requested complete corpus. The current output covers 109 single-control numeric scopes provisionally, proves 11 scopes blocked, and leaves 205 scopes unresolved. A provisional value meets its stated numeric bounds; it is not proven to satisfy the draft's prose, fixture conditions, or the vendor's actual rules. No CAD authoring, execution, or acceptance was performed.

## Run

```sh
python3 re/solidworks/RecipeDrafts20261217/Cases/GenerateCases.py
python3 re/solidworks/RecipeDrafts20261217/Cases/CheckIndependence.py --allow-partial
```

The generator requires Git and Python's standard library. It verifies every draft byte against `--source-revision` (default `aeccd708818bce5b566d24926e7d8e5df073d6c1`), records the draft hashes and `--seed` (default `20261217`), and writes the five JSON outputs here. Use `--output-dir` to write elsewhere. Existing files in the output directory are overwritten. Different source revisions are accepted only if their draft bytes match the working tree.

For eligible single-control numeric drafts it produces eight distinct in-bound values including both bounds, two distinct held-out values, and one value just outside each bound. Integers use whole-number sampling and adjacent invalid values. The two held-out values are excluded from example and variation values, their pairwise midpoints, and one-step extrapolations `2a-b`. This is the existing draft audit's interpretation of numeric collinearity; it is not a general multi-dimensional geometric collinearity check. Each held-out scope and the complete held-out document have SHA-256 seals over canonical UTF-8 JSON (sorted keys, no whitespace, without the seal field). The hashes detect changes but do not encrypt or hide the held-out data.

The checker independently verifies input hashes, output inventory, numeric bounds, seals, counts, and these exclusions for the generated subset. It exits unsuccessfully without `--allow-partial` while unresolved scopes remain. It does not prove prose constraints, native validity, or independence for unresolved scopes. `Unparsed.json` preserves the setup, control notes and unresolved questions for review; it is not an exhaustive parser of the other prose fields. `Blocked.json` retains the existing feasibility proofs and adds six exact single-integer-domain cardinality proofs. Unresolved means no conclusion, not proven feasible or blocked.

`family:drawing:drawing-sheet`, `family:drawing:layers`, `family:drawing:drawing-blocks`, and `family:drawing:detailing-mode` each have a single integer domain of eight values. `family:simulation:fixture` has six and `family:strictdata:precision-and-formatting` has nine. Eight distinct variations plus two disjoint held-outs require ten values. These are in addition to the previous five blocked scopes. The other gaps include multiple controls, enums, prose constraints, and integer domains for which the bounded search did not find a split. The requested 320 complete scopes therefore cannot be honestly claimed from the current domains.

## Reproducibility evidence

Two default generation runs produced byte-identical outputs with SHA-256:

```text
94180201439279ee33acf73f44517617042c4215b7f6ed93541f046284ed8068  Variations.json
2ff33bfd96945b8f8fb13b2b62f3ba93242ee7d85a8744e4d785d1fdf6d3709e  HeldOut.json
cc86cfdb49dde36f3d6ee306102e13c15377559f2d32f461ff1d29af294a3524  Invalid.json
ec0ac894fac32af69198161152c1e70ab7519eca83dd0b9ccce2b26063f21cf4  Unparsed.json
0bcad8b44c17e42fe652b38d2de8ebcd1b37966ab49052c0f2ebbc02060c7ed2  Blocked.json
```

The checker passed for the 109 provisional scopes with `--allow-partial`; the default command reported the 205 unresolved scopes and exited unsuccessfully. The original `CheckFeasibility.py` remains available to reproduce its narrower integer audit. Freeze an actually complete, reviewed independent split before using it for inference.
