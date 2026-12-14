# Measured sketch observations do not qualify archive identity

CAD success criteria remain unmet. No converted output was loaded, rebuilt,
edited or measured in this task. There is no qualified production decoder fix.
The complete atomic contract in [the promotion findings](../SketchPromotion/Findings.md)
and the existing authored-state guard remain binding.

## Task and source authority

Task `A08c-SketchIdentityCorrelation`; owner: Codex research worker;
branch `codex/sketch-identity-correlation`; delivery: normal [PR #550](https://github.com/TryUniCAD/Kit/pull/550).
The minimal dependency is PR #547 at
`fe1ac390845b1b192a026cd4dcf6b73e62f410e2`, including PR #546 at
`40b3b537d80a57d2f27f4e6d461ce172d082b450`.
The independently executed offline decoder remains
`418054187812fcd21d275d172081b2cc7ef10eaa`, complete source fingerprint
`23a488914675a976203a279b33d157840102d6809effe414a5cd322fe1248e56`.
Both upstream PRs were refreshed from GitHub on 2026-12-09; both remain open.
Their external review/CI gaps do not establish readiness of this dependent change.

Parent authenticated a retained P03 discovery file, its independent fresh-process
repeat, and a baseline/width-labelled saved pair from the same discovery capture.
This worker re-executes the existing #547 verifier against their exact artifact
hashes and reads only those retained inputs with the pinned offline decoder.
The selection remains parent-authenticated; a local manifest declaration is not
an independent split eligibility proof. No held-out values or layout are read.

The three parent-owned native processes each used one startup, healthy controls
before and after, zero native exit and no forced cleanup. Parent verified all
305 native source pins and unchanged staged/original inputs. Parent admitted
installed build `34.4.1.1011`; the collector's `exact_application_build` field
actually contains API revision `34.4.1`. These are separate observations.
This worker launched no native application, analyzer, REA session or live model.
All 174 cumulative pipeline charges and the exhausted 24-action OwnerTrace remain
unchanged. Raw inventories, CAD, tokens, names and private paths stay local.

## Measured facts and limits

All four inventories (first, repeat, pair baseline, pair edit) contain 2 native
sketches, 5 points, 4 segments, 1 contour, 8 relations, 1 region and 25 features.
The native origin sketch contains 1 point and 1 relation. The profile sketch
contains 4 points, 4 segments and 7 relations. Direct API line calls supply
8 endpoint observations; the contour supplies 4 segment memberships.
Two relations expose display-backed parameter names and roles. No independent
parameter scalar, expression, tolerance or suppression inventory is supplied.

Ten relation operands have numeric pairs present in the enclosing sketch roster.
One point operand does not. Numeric membership is only a candidate until owning
sketch identity is established independently. Persistent references are opaque
and do not resolve that owner. The existing
[P04 current/definition operand finding](../../../../Documentation/Gotchas/Conversion/SolidWorksSketchRelationOperands.md)
already explains why consuming-sketch proxies and definition operands must remain
separate. It does not prove which new retained operand owns the missing identity.

The independent same-file repeat agrees on token-free API observations. The
baseline/width pair agrees on point ID rosters, line IDs and ordered endpoints,
relation types and ordered operand IDs, and contour membership, under equal
owner labels. Its token-free complete metadata differs in dimension `full_name`
fields (two relation-backed and three feature-backed). Display parameter names
and roles can be compared separately without treating a qualified name as an
identity. No opaque token comparison or full-name normalization proves cross-save
stability. The width label is source lineage, not measured width-value readback.

Four region edges carry opaque references, not native sketch entity IDs. The
extrusion reports no explicit selected contour/region and an empty selection
array. Neither a closed contour nor that empty selection establishes the saved
`moSketchRegion_c` identity, boundary order, orientation or downstream ownership.

The public decoder reaches one typed `sgSketch` through `BindLineLoop` per input.
That observed profile has 5 point records, 5 line records, 2 point-distance nodes,
4 one-operand logical rows, 1 two-operand logical row and 1 region node. One point
has a nonzero subtype. All five line wrapper flags are zero. This is the traced
promotion scope, not an exhaustive archive sketch census. The API's 1+4 point
split and 4 segments do not identify which archive entries are authored, derived,
proxy, suppressed or deleted. No extra record is discarded to force agreement.

One line has a nonpositive `f08` permanent-ID candidate, a nonpositive `f0c`
creation-ID candidate and `fd0 != 1`. These violate the existing `ReadLineSegment`
ordinary-record checks. All lines pass that method's wrapper-flag, `fd4` and
`fe8` checks. Those are source-confirmed admission predicates, not an active,
deleted, construction or helper classification. No recorded exact-build loader
status accessor has been connected to that fifth line here. The point subtype,
external ownership and deleted/helper classification remain unresolved. The
type-9 suppression/deletion evidence in P04 concerns a different recorded
relation; it cannot label this fifth line by analogy.

Stored point/line `f08`/`f0c` pairs give zero whole-roster candidates for either
native sketch. This refutes direct equality of the complete observed rosters
under that proposed pair rule for these inputs. It does not refute partial
per-entity correspondence or establish the correct index domain. No alternative
based on coordinates, array position or token bytes is substituted.

## Reused loader and projection authority

| Authority | Confirmed or partial knowledge retained | New limit |
| --- | --- | --- |
| [P04SketchGeometry](../../../solidworks/records/P04SketchGeometry.md) | Exact-build generation-19000 point/line traversal, local axis codes 4/5, ordered distance operands, type-9 suppression/deletion evidence | Does not equate this P03 API roster with every typed point/line record |
| [SketchHandles](../../../solidworks/records/SketchHandles.md) | Historical `EntIndex`, `RefId`, `DimOnCM`, leaf grammar and extended escape | Historical build addresses are not current GetID getter authority |
| `SketchG2Decode/Findings.md` at `99b6ceab704050590b8754207d85307c05732a6d` | Current image SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`; G2 count helper `0x4c59efa0`, serializer `0x4c59d120`, value base `0x4c59cb20`, common handle `0x4c834da0`; zero-to-one runtime fixup retained separately | Structural record/handle closure leaves portable identity, flags and parameter semantics unqualified |
| `Core/RectDistances.py` | Bounded rectangle scalar ownership, ordered endpoint pairs and existing public parameter checks | Legacy spans/bindings are prerequisites, not aliases for arbitrary typed/native IDs |
| `Core/RectRelations.py` | Existing rectangle axis and origin projection preserves established neutral IDs | No new owner mapping or complete typed promotion contract follows |

The current image hash above also bounds current `sgSketch::Serialize`
`0x4c58f790`. No address from another build is adopted. This task adds no loader
authority. Existing confirmed bounded semantics remain confirmed. The new
typed/native/neutral bijection is **not found**. Parameter role/flag domains,
region ownership and authored/derived classification remain **not found** for
the proposed broad promotion. Record traversal alone is not semantic closure.

## Independent P1 and P2 inspection

P1: inspected `BindLineLoop`, `ReadLineLoop` and `CheckLineScope` at the pinned
decoder. The successful ring replacement sets `dimensions=()` and
`constraints=()`. The nonempty dimension/region guard prevents these retained
inputs from reaching that replacement. No guard is changed and no partial
promotion is proposed. Offline neutral hashes remain separately recorded.

P2: inspected `ReadLinePoint`, `ReadLineSegment`, `LineIndex`, the native
collector, `RectDistances` and `RectRelations`. Array slots, creation/permanent
IDs, direct/extended handles, API ID pairs, owner references and neutral IDs
are distinct domains. An out-of-roster operand is kept unresolved. An in-roster
numeric pair does not prove owner equality. No geometric or positional repair is
used; region tokens and full names are not identity witnesses.

## Next falsifiable registered probe

[NextProbe.json](NextProbe.json) registers a retained-input owner-scope probe,
planned and not dispatched. Parent retains native admission; creation-order
authoring is excluded and remains with its independent owner. The probe must
record both current and definition operand interfaces and their direct owning
sketch feature names/identity comparisons, not only persistent-reference bytes.
It must connect exact-build GetID getter/member semantics to stored handle
domains before any archive identity rule qualifies. It must preserve every
unresolved origin/external operand and the empty selection result.

Prediction: numeric pairs that appear equal across sketches can be distinguished
by independently observed owner scope; direct and definition operands can then
be tested against the existing P04 proxy finding. Falsifier: owner observations
are unavailable, ambiguous, or disagree with the proposed scoped association.
That result remains unresolved; it does not license a global ID join. This is a
missing collector/verifier capability, not a request to repeat creation controls.

Only after complete parameter, relation, region and flag obligations qualify may
an atomic decoder change be independently tested. Held-out evaluation follows a
frozen complete rule; target load/rebuild/edit acceptance remains a separate gate.
