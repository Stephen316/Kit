# Direct origin links on projected part copies

Run the [working part comparison](WorkingRelationships.md) and inspect
`neutral_replay.origin_replay`. For [parent contrasts](ParentContrasts.md)
the corresponding evidence lives in each save's typed trace.

The first candidate digest covers the projection changes. A second copy
applies [typed origin links](SketchOriginDependencies.md) and records its
own digest and changed feature names. The origin sketch depends on its
plane and the profile depends on the origin. The extrusion still takes
only its profile as input. The [inventory comparison](ProjectionInventory.md)
expands that ancestry for comparison with native parent lists only after
the second copy validates. Check for a held origin even when the projection
copy passed. Neither copy replaces the strict document or enables export.

## Offline evidence

With reader `2db4199026dc3`, both paths agreed on 34 saved parts across
nine training cases and eight previously scored cases. Each inventory
identified one empty manager and no unresolved rows. Per save, the verifier
rejected five altered parent lists, four changed owner ids and a reordered
sketch list. Both private score files retained their original digests.

All inputs were exposed before this combined replay. This checks regression
behavior only. It does not independently validate the combined rule, the
curve operation or native conversion.
