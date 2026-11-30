# Passive labels are not snapshot record addresses

Expected: a snapshot root has an internal passive ID that can be compared directly to a Design cache ID.

Actual: the prism snapshot has ordered body records with unset body keys.
Design's passive generator supplies the labels for the solid, profile and sketch roots through `scanOrderIndex`.
The cache and sketch consumers must agree with that ordered mapping.
Snapshot record addresses and Design passive labels occupy separate namespaces.

Validate the complete snapshot topology and its semantic root roles, then check the reciprocal Design owner graph and ordered labels.
Do not compare a passive label to an ASM record address or require captured labels from a particular save.
A coordinated label change differs from changing one consumer or swapping scan slots.

Evidence: [snapshot data model](../../../../../../re/Fusion/Reconstruction/SnapshotAuthoring/SnapshotDataModel.md#snapshot-ownership-differs-from-the-solved-body-map),
[cuboid ownership joins](../../../../../../re/Fusion/SavedCuboidGeneration/PrismSnapshotEvidence.md#archive-ownership-boundary).
Reader integration coverage does not establish native acceptance of a newly relabeled archive.
