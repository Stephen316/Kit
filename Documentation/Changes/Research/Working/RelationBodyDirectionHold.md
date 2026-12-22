# Relation-body and extrusion direction hold

The schema-1 `moRelation_c` body remains **held**, not a general typed reader.
No v3 prediction, regression or validation has been run, and no native
acceptance is claimed. The pinned reader remains unchanged at
`1a79a30326a9d241f4a913b9d3ac23ccf77114a8`.

## What is known and what is not

The reader's `KRelMgrFields` maps the manager's `suObList`, cache and tail,
but neither its part schema/layout maps nor the archive body definitions supply
`moRelation_c` or its nested equation classes. `CheckRelMember` independently
rejects any nonempty relation list even if the body dispatch is extended.
There is therefore no complete typed graph from adding this one name.

The existing native observations in `P04AtomWalk.md` identify the relation
source CString, followed by a `u16` and a dword; the bounded P04 reader
requires `(512, 0)`. `P04SketchGap.md` records two typed sides and the
relation trailer (two dwords, CString, three dwords), including two native
return positions. `CutEqBody.py` further checks exactly one dimension target
and eight particular centering-expression operands, their owning relation,
source text, sequence, label and evaluated values. These are real constraints
for this bounded centering walk, not a generic relation-body grammar. The
historical `Equations.md` gives the same six constant bytes but also reports a
separate global-variable object chain. It does not establish the changing
state or legal values of the post-string `u16` and dword, whether either
selects another payload layout, the full set and framing of possible side
operands, or the global-variable wrapper/component body. No other-schema
relation body exists in the pinned archive layout maps for a cross-schema
comparison. A P04 return boundary alone cannot decide those branches or their
general corruption checks. In particular, interpreting the six bytes as a
constant or skipping to the next recognizable class is not a proof.

`CheckRelationBody.py` first inventories the two run rosters: 295 distinct
source/path pairs passed their SHA-256 checks, after excluding 64 reserved or
conservatively excluded revolve source entries by metadata. Searching the
configuration streams for a structurally parsed `moRelation_c` class-definition
tag found 11 candidates, all schema 1. This search does not discover class
references or prove object boundaries, and cannot exclude an earlier unsupported
body or an unrecognized encoding. The same script then uses the existing
**cut-specific**, not generic, reader on the 11 disclosed P04 sources already
recorded in `/tmp/final/Ranking.json`.
All hashes matched; all 11 completed their two contiguous relation walks and
all 11 ordinary typed graphs still held on the unsupported relation. For
baseline A, the two intervals were `[3354, 18971)` and `[18971, 20361)`;
the manager returned at 20393 with next map index 230, agreeing with the
recorded native witnesses. A truncated configuration, a damaged relation
class name and a changed relation schema were all rejected by the cut reader;
the truncation was rejected by the enclosing split boundary. These checks do
not establish arbitrary-body or extension refusal. Metadata in the completed
runs reports 11 such typed holds in `/tmp/full2` and none in `/tmp/ladder`;
that is not proof that no earlier unsupported class masks another relation,
or an exact relation-boundary census of all non-reserved parts. Reserved V8,
P05/revolve and hidden-window sources were not opened.

```sh
PYTHONPATH="/tmp/reader753/src:$PWD/re/automation:$PWD/re/automation/InferenceGrid/Authoring" /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckRelationBody.py
# inventory: {'sources scanned': 295, 'sources with candidate class definition': 11} excluded source entries: 64 candidate schemas: {1: 11}
# definition search does not identify references or prove object boundaries
# [the process prints the source hash and exact intervals for each of the 11 files]
# baseline relation intervals: [(3354, 18971), (18971, 20361)] manager end: 20393 next map index: 230
# truncated: ArchiveError second split end: got 42879, expected 18970
# corrupt class: ArchiveError typed archive pointer at 3354 (XoRelation_c): got False, expected True
# wrong schema: ArchiveError archive schema 2 differs from 1
# {'typed_hold': 11, 'bounded_cut_walk': 11, 'baseline_negative_controls': 3}
```

## Controlled evidence needed

On a fresh independent P04-style XY control, retain the 40 x 20 x 10 mm boss,
10 x 8 x 4 mm centered blind cut, and both dimension-bound centering
relations. Save and measure an active baseline; then disable exactly the first
relation without changing text or its target, save and independently reopen;
re-enable it, save and independently reopen the same control. Record native
relation text, enabled state, dimension targets and evaluated values, feature
order, body count, volume, centroid, source and measurement hashes and all
reopen diagnostics. A source-bound serializer trace recording typed read widths,
positions and both relation/manager returns for each save would distinguish
whether the `u16` or dword changes and whether their state changes the side or
trailer framing. Merely observing a different six-byte value is not proof of
its full legal domain. Repeat with one global variable bound to a dimension and
its text/value changed while retaining the other relation, to identify the
unmapped variable wrapper and operand branch. These are **discovery**, not
blind validation.

The existing supervised P04 authoring path creates two enabled centering
relations with `Add2`; it has no declared operation to disable/re-enable a
relation or create a global-variable expression, nor a declared serializer
trace capture. It cannot execute this discriminator as written. Those
capabilities require a separately reviewed capture-path change and owner
admission; this research does not run the vendor or bypass the guard.

A separate exact future extrusion blind request is in
`re/automation/Acceptance/RetainedExtrusionV3/BlindCaptureRequest.json` and
`BlindCaptureRequest.md`, with executable P03 cases in
`BlindCaptureCases.json`. Offline case normalization and request-shape checks
passed for both cases; separate offline `PrepareBatch` calls each prepared one
case. A direct P03 request with a negative direction option was refused. None
of these checks used a live snapshot, admission or capture. The
supervisor must prove the final same-control reopen occurs after the challenge.
The current generic P03 readback does not directly measure create versus join;
an independent first-operation measurement path is also required.
Because the relation and first-operation prerequisites are unresolved, no v3
rule or promotion record is made and the gate cannot report a v3 verdict.
Once a valid candidate exists, no validation cohort currently exists; the gate
must hold rather than reuse consumed sources. V1 and v2 remain unchanged.
