# Constrained line ring promotion remains unqualified

CAD success criteria do not pass. This task measured no target load, body count,
volume, centre of mass, feature inventory or driving edit. No production decoder
change qualifies from this evidence. The existing refusal remains intact.

## Source and observations

Task: `A08c-SketchPromotion`. Owner: Codex implementation worker. Native oracle:
parent worker only. Delivery: normal [PR #546](https://github.com/TryUniCAD/Kit/pull/546).
Decoder source: `418054187812fcd21d275d172081b2cc7ef10eaa`.
Controller source: PR #543 at `dfa84cefaf778aecc6b678272c84816cbe642b94`.
Neither source was modified. The complete working decoder source fingerprint is
`23a488914675a976203a279b33d157840102d6809effe414a5cd322fe1248e56`.

The original retained reader receipt describes process cancellation in
`CatalogueReader/Service.py:90`, not a decoder guard. The independent prior
diagnosis is bound by SHA-256
`359d3809ba35c6fbd10f8c173c6ff4e5277db5dd1105db339467027e0cc03ca1`.
This task did not rerun or reclassify that historical attempt.

The new tool exercised the existing public reader on two retained discovery
archives in two fresh processes each. Both repeats produced identical facts and
complete neutral JSON hashes. Both returned `DepthOwner`, `ExtrudeOwner` and one
`ExtrusionFeature`. Both failed `dims` and `f5d8` in `CheckLineScope`, returned
`None` from `BindLineLoop`, and preserved the original `NativeModel` in
`WithTypedNative`. Their neutral hashes equal the prior retained baseline/edit
documents. This establishes repeatable diagnostic behavior, not semantic completeness.

The declaration was selected through the existing investigator dataset and
`CatalogueReplay.capture_inputs`. The local selection receipt binds the inputs.
No held-out values or layout were read by this diagnostic. The original 166
pipeline charges and exhausted 24-action OwnerTrace attempt were not changed.
No native application, analyzer, REA session or live model was started.

`ProcessProof.json` contains the sanitized process results. Full structural
inventories, selection manifest, archives and revision-bound handoff remain local.
The tool omits scalar values, names, private paths and exception messages from
its report. Its caller-supplied discovery declaration is not an eligibility proof.

## Existing knowledge and its limits

The pinned `SketchG2Decode/Findings.md` records exact-host module SHA-256
`2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`.
It records `sgSketch::Serialize` at `0x4c58f790`, counted G2 helper `0x4c59efa0`,
`sgValG2Dim` serializer `0x4c59d120`, inherited value serializer `0x4c59cb20`
and common G2 handle serializer `0x4c834da0`. Its supported saved generation is
19000. It proves bounded record and handle traversal, with independent retained
controls and held-out grammar checks. It explicitly leaves portable qualification
open. PR #518 was refreshed on 2026-12-09: closed, head
`99b6ceab704050590b8754207d85307c05732a6d`. Closure does not establish integration
or acceptance. This task relies on the explicit trusted decoder source above.

`Archive/Bodies/Layouts/Resolved/SketchFields.py` owns counted `val_g2`, `log_g1`
and `log_g2` rows. `Saved/PointDistances/BodyFields.py` retains two entity handles,
four unsigned words, a guarded null plane and direction after the common base.
It preserves the wire value independently from the loader's zero-to-one fixup.
`Saved/SavedCurves.py` gives `moSketchRegion_c` an owned `suObList` at `f08`.
These are structural layouts. They are not a complete solver or identity contract.

Existing knowledge must be reused before requesting new oracle work.
`re/solidworks/records/P04SketchGeometry.md` records current-build axis dispatch:
type member `f80` codes 4 and 5 select local horizontal and vertical satisfaction.
Its eleven controls match 88 axis bindings and 66 ordered distance operands.
It also records type-9 two-point coincidence, separate suppression and deletion
words, and a deleted record whose first point no longer exists. Deleted handles
must be retained without inventing a participant. This is stronger evidence than
class traversal and must feed the new contract, rather than being rediscovered.

`re/solidworks/records/SketchHandles.md` records the older 2025 serializer's
`EntIndex`, `RefId` and `DimOnCM` names, the `0x777f` extended index escape and
the fixed leaf nature of modern handles. Its addresses and older generations
are historical authority only. Current-generation layouts preserve analogous
fields, but a complete current typed-to-neutral ownership mapping must still
be reconciled against the recorded current-build controls.

The discovery sketch contains point-distance nodes with parameter/name owners,
logical line and point-pair rows, distance displays with G2 handles, and a region
containing line handles. They cannot be treated as empty metadata.

Existing `Core/RectDistances.py` checks exact authored endpoint pairs, scalar
ownership, public parameter identity and operand order for its bounded rectangle
route. `Core/RectRelations.py` binds saved axis and origin relations to existing
neutral identities. These routines depend on legacy profile/member spans and
rectangle bindings. They do not prove that typed graph indices, creation IDs,
permanent IDs and region handles are interchangeable.

The neutral model already has `ConstraintRef(entity_id, point)`,
`SketchRelation(parameter_id, driving, suppressed, provenance)`, sketch parameter
IDs and ordered closed-profile entity groups. Retaining a native code in attributes
does not supply its portable meaning.

## Independent P1 and P2 inspection

**P1: authored state loss if admission is widened.** At the pinned revision,
`Core/TypedResolved/Lines/BindLineLoop.py` replaces both `dimensions` and
`constraints` with empty tuples after reading an ordinary ring. `CheckLineScope`
currently prevents nonempty relation state from reaching that replacement.
Removing the guard would make this path erase authored state. This is a
source-confirmed hazard of the proposed broadening, not a demonstrated defect
in the current guarded route. No such broadening was made.

**P2: wrong semantic identity despite matching geometry.** `ReadLinePoint` uses
array index and creation ID, plus adjacency handles. `ReadLineSegment` uses array
index, permanent ID, creation ID and explicit endpoints. `ConstraintRef` instead
requires a neutral entity and subelement. A positional match cannot distinguish
coincident entities. Region membership must resolve through the same bijection
as logical relations, dimensions and downstream profile selection. Existing
rectangle projection is useful precedent, not evidence for a new index alias.

## Complete promotion contract

Promotion must be atomic. Any unqualified field or identity leaves the original
projection and unresolved receipt intact. The contract must cover all these items:

1. Exact saved generation, runtime class, schema and context admission, counts,
   reference map ownership, nullability and unsupported branch refusal.
2. A one-to-one mapping between native point/line handles, array slots, permanent
   and creation IDs, neutral entity IDs and endpoint subelements. Preserve operand
   order, shared endpoints, separate coincident entities and origin identity.
3. Every value dimension's parameter identity, name, units, value, expression,
   driving/driven and suppression state, tolerance and configuration ownership.
   Preserve original wire state separately from runtime fixups.
4. Every logical relation's semantic kind, ordered operands, flags, origin or
   external references, redundancy and suppression behavior. Cover all rows once.
5. Region ownership, ordered boundary members, orientation, multiplicity, holes
   and the exact downstream profile selection. Geometric closure alone is insufficient.
6. Display/reference links and every remaining manager: either interpret authored
   meaning or prove derivation/optional behavior with loader and independent controls.
7. Preserve support plane, frame, feature/profile identity, parameters, constraints
   and provenance through the neutral sketch and extrusion. No emptying replacement.
8. Compare complete documents and inventories against independent source truth;
   retain existing refusals. Freeze the rule before sealed evaluation. Require
   target load/rebuild/edit measurements with healthy controls for CAD acceptance.

## Exact open semantic fields

The missing rules below concern this new atomic typed-promotion route.
Confidence is **not found** for the unqualified mappings and domains, not for
previously confirmed bounded semantics. Existing wire layouts, axis codes,
coincidence observations and historical handle names remain recorded knowledge.
This task supplies no new loader authority.

| Record/path | Missing authority and qualification |
| --- | --- |
| `dims.val_g2[*].d.f28` | Parameter/name owner identity, expression/configuration binding, flags and neutral parameter bijection |
| Common dimension `f48`, `f50`, `f60`, `f80`, `f90`, `f94`, `f98` | Semantic domains, role/suppression/tolerance meaning and cross-field invariants |
| Value-base `fa0` and conditional transform | Legal transform semantics and portable frame composition; unsupported transforms still refuse |
| G2 `h1`, `h2`; handle `idx`, `f18`, `f1c`, `f08` | Direct versus extended index domains, origin/sentinel meaning, owner scope and endpoint bijection |
| G2 `f180`, `f184`, `f1b8`, `f1bc`, `plane`, `direction` | Semantic role, legal combinations and direction dependence; preserve zero fixup provenance; non-null plane remains unsupported |
| `dims.log_g1[*].d` and `dims.log_g2[*].d` | Reuse recorded axis/type-9 semantics; qualify typed operand identities, suppression/deletion and `fa0`/`fa4` domains without resolving deleted participants |
| `dims.f118`, display owner and `moSkDimHandleValG2_c` | Display-to-value identity, parameter association and authored versus derived presentation fields |
| `f5d8.items[*].o` / `moSketchRegion_c.f08` | Region membership/order/orientation, region identity, repeated handles and downstream selected-profile ownership |
| Other managers checked by `CheckLineScope` | Prove complete supported content or retain refusal; observation of zero is not a universal default |

The registered experiment plan is `Experiments.json`. It names evidence needed
before implementation. No experiment was charged or dispatched here. Missing
capabilities are an authenticated whole-sketch semantic contract verifier and
independent native observations for the above fields. The diagnostic inventories
do not resolve handles, infer relation codes or authenticate a held-out split.
