# Distinguish passive labels from snapshot record addresses

The saved-cuboid reader binds the snapshot's ordered solid, profile and sketch roots to passive labels supplied by Design.
Those labels are not duplicated as root IDs inside the snapshot.
The typed snapshot decoder validates its complete topology and role ordering independently.
The Design-side validation checks the corresponding tool cache, region cache and sketch consumers against the supplied label order.

The shared archive integration suite now consistently renames all three consumers, the scan labels and `nextId` on four saved controls.
It requires unchanged typed snapshots, unchanged projected geometry and parameters, and complete typed state after durable JSON readback.
Existing uncoordinated root-label and swapped-order cases retain their strict refusal requirements.
No production validation is relaxed and no new native writer admission is enabled.
The repaired parent ancestry moves geometry validation into `ReadPrismGeom` and adds a separate face-style path.
Conflict resolution keeps the ordered prism-root validation with the unstyled saved-prism branch and preserves the parent's journal-based styled validation.
The regular body and region checks run once in that geometry boundary.

Verification: all 14 focused real-archive ownership cases passed on Python 3.14.6.
The complete saved-cuboid integration folder then passed all 54 cases in 20.83 seconds.
These tests use the existing complete-suite discovery and merge-queue planner.
No relabeled archive was measured in Fusion; the result establishes the reader's label mapping only.

See the [snapshot field model](../../../../src/convert/Formats/Fusion/DocumentCodec/Auxiliary/PrismSnapshot/Models/PrismSnapshot.py),
[record emitter](../../../../src/convert/Formats/Fusion/DocumentCodec/Auxiliary/PrismSnapshot/Writing/SnapRecords.py),
and [recorded ownership evidence](../../../../re/Fusion/SavedCuboidGeneration/PrismSnapshotEvidence.md#archive-ownership-boundary).
