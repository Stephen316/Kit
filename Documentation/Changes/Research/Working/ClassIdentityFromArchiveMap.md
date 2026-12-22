# Recover feature class identity from the linked archive map

`re/automation/InferenceGrid/Authoring/Independent/ClassIdentity.py` exposes
`identify_class(source_bytes, native_object_id, span)`. `span` is the single
`feature-record` provenance span, as a mapping or provenance object. It returns
`identified` with class, schema, and tag/reference/definition evidence, or
`held` with a reason. It does not change a document, rank, source, or reader.

The class and object map share the inherited configuration counter. A new-class
archive tag allocates the descriptor and object; a class-reference tag allocates
only the new object and resolves the descriptor in that map. The resolver walks
the typed prefix, including nested allocations. It binds a resolved root to the
same source-derived native object ID, name, and recorded feature boundary; it
checks the mapped class and schema against the defining tag. The typed body must
end exactly where the tag of the next record starts, or at the record end. It does not guess a
class from a feature type, name, nearby descriptor, or fixed byte offset.
Inherited descriptors without an observed defining tag, unsupported maps or
prefixes, wrong-kind or invalid references, ambiguous owners, and inconsistent
boundaries remain held. Only ordinary version-19000 Config-0 archives are in
scope. The known neutral class is not an input to the resolver.

No ranking or reader calls this module yet. To integrate into gap ranking, after checking the original source hash, select
the one `feature-record` span for the neutral feature and call
`identify_class(raw, step['attributes']['native_object_id'], span)`. Use the
returned class only for an `identified` result; retain the original gap on
`held`. Do not classify or manufacture a span for records without one. This is
an identity hint, not decoded feature semantics or native acceptance.

## Verification

With Python 3.14 and `/tmp/reader753/src` on `PYTHONPATH`, run:

```sh
PYTHONPATH=/tmp/reader753/src /tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckClassIdentity.py --run /tmp/full --cohort training
```

The check pins both source and finished document hashes and counts native
fallback records, not designs or gap groups. Across 53 non-V8 parts, it
identified 76 previously blank classes (all planes) and held 403: 305 missing
feature spans, 44 unavailable configuration maps, 30 typed owners not reached,
20 unavailable typed prefixes and four invalid identities. The blind positive
control identified 500 known-class records with zero contradictions, holding
355 more. The body-end rule added after review holds 49 of those records. It
also refuses a valid reference to the wrong class, which the first version
accepted. One corrupted out-of-range class reference, a class reference to an
object slot, a missing configuration map, an out-of-range span, and a wrong
owner all held. Eleven parts could not build the configuration map; a traced
example stops at unsupported `moRelation_c` schema 1. Prefix and boundary
holds remain unresolved rather than inferred.

## Frozen V8 evaluation and limitation

An earlier version of the resolver was frozen before running the V8 cohort
once with the same command and `--cohort v8`. All 1,420 blank-class records
held: 1,042 for unsupported archive generation, 376 for invalid or missing
feature spans and two for invalid identities. All 1,090 known-class controls
also held (1,027 unsupported generation, 63 invalid spans); therefore zero
contradictions is **not** a positive-control pass for this cohort.

Before freezing, an exploratory command inadvertently displayed one V8 receipt
and initial fields of its neutral document, including embedded record-data
bytes. Those data and V8 outcomes did not inform the rule, but the exposure
breaches the reserved-holdout protocol; this is not a strictly blind holdout. No vendor runtime,
writing qualification, semantic qualification, or native acceptance was
performed.

## Counts by native type

Counts are records, not distinct designs. Columns distinguish blank-class
records from known-class blind controls; `-` means zero. Codes: I identified;
M configuration map unavailable; P typed prefix unavailable; N typed owner not
reached; B typed owner span mismatch; S invalid or missing feature span;
X invalid identity; G unsupported archive generation. Each code is followed by
its exact count.

### Non-V8 development cohort

This table predates the body-end rule. That rule holds 38 more Solid Bodies
records and 11 more Sketch records.

| Native type | Blank class | Known-class control |
| --- | --- | --- |
| Ambient | S53 | – |
| Annotations | – | M11, B38, P4 |
| Comments | – | M11, I42 |
| Design Binder | – | M11, I42 |
| Directional | S159 | – |
| Equations | – | M11, P4, I38 |
| Exploded Views | S40 | – |
| Favorites | – | M11, I42 |
| History | – | M11, I42 |
| Lights and Cameras | S53 | – |
| Markups | – | M11, P4, I38 |
| Notes | M11, N30, P12 | M11, N30, P12 |
| Plane | M22, P8, I76 | M11, P4, I38 |
| Revolve | – | P7 |
| SOLIDWORKS Materials | – | M11, P4, I38 |
| Selection Sets | – | M11, I42 |
| Sensors | – | M11, I42 |
| Sheet-Metal Master | X4 | – |
| Sketch | M11 | M22, P15, I69 |
| Solid Bodies | – | M11, P4, I38 |
| Surface Bodies | – | M11, P4, I38 |

### V8 frozen evaluation

| Native type | Blank class | Known-class control |
| --- | --- | --- |
| AdvancedHole | G2 | G4 |
| Ambient | S57 | – |
| Annotations | – | S3, G54 |
| Axis | G3 | G11 |
| Body-Delete/Keep | – | G3 |
| Chamfer | G26 | S2, G28 |
| CirPattern | G7 | G9 |
| Comments | – | S3, G54 |
| Cut | G3 | G3 |
| Cut-Loft | – | G5 |
| Cut-Sweep | G3 | S3, G3 |
| Design Binder | – | S3, G54 |
| Directional | S165 | – |
| Equations | – | S3, G54 |
| Exploded Views | S57 | – |
| Extrusion | S3, G32 | S3, G1 |
| Favorites | – | S3, G54 |
| Folder | S3 | S1 |
| Helix/Spiral | – | S3, G1 |
| History | – | S3, G54 |
| Hole Thread | G8 | G3 |
| HoleWizard | G17 | G21 |
| LPattern | G17 | G6 |
| Lights, Cameras and Scene | S57 | – |
| Loft | – | G10 |
| Markups | – | S3, G54 |
| Mirror | G19 | G17 |
| Notes | S3, G54 | S3, G54 |
| Plane | S6, G204 | S3, G54 |
| SOLIDWORKS Materials | – | S3, G54 |
| Selection Sets | – | S3, G54 |
| Sensors | – | S3, G54 |
| Sheet-Metal Master | X2 | – |
| Shell | – | G4 |
| Sketch | S25, G637 | S6, G132 |
| Solid Bodies | – | S3, G54 |
| Surface Bodies | – | S3, G54 |
| Sweep | G6 | G5 |
| Tables | – | S3 |
| VarFillet | G4 | G5 |
