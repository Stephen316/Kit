# Analytic verification of saved rectangular Boss partitions

The six pinned SOLIDWORKS 34.4.1.1011 saves agree with the signed solid implied
by their actual sketch, local support frame and blind Boss. All three
shape-changing partition substitutions remain unlinked in the public SDK.
A fourth substitution preserves the exact solid and the checked numeric owners
while changing the persisted partition bytes. The SDK keeps it unlinked too.

The verifier uses the [immutable saved archive and native readback audit](SavedBodyOwnershipEvidence.md)
and the separately pinned #121 reader. That reader proves the complete Config
and CMgr graphs and the actual configuration atom. The narrow research
continuation through the trim surface proves a terminal read of the Boss,
its transfer to that atom and its use of four actual profile segments in
the resolved support frame. The generic linked SDK still refuses at its
unsupported trim surface. The compact scene reader still rejects the observed
node flags on the ordinary path.

## What the comparison binds

| Boundary | Evidence on every genuine saved archive |
| --- | --- |
| Active cache | Exactly one public partition payload has the selected source stream and the same normalized digest as the complete typed active cache. The compressed source stream digest is retained independently. |
| Native owner | The complete typed body tree validates the solid and void sides, reciprocal shell/region links, complete face and trim inventory, and the actual owned attributes. The raw body, solid-region and solid-shell wire ordinals are 3, 38 and 7 on this cohort. These values are observations rather than guard constants. |
| Public record identity | All six face, six loop, 24 coedge, twelve edge, eight vertex, twelve line and six plane IDs agree with the wire ordinals owned by the typed body. The #121 `XmtCursor.ReadIndex` subtracts one from a short wire ordinal when building its internal typed graph. Public per-record IDs use the original wire ordinal. The public body and region IDs are derived; their containment is checked through the public shell and the exact payload. |
| Authored shape | The four line records close one rectangle. The verifier derives corners, caps, side walls, volume and centroid from those four line endpoints, the checked support frame and the signed blind depth. No expected geometry comes from the partition. |
| Orientation and trimming | Each face owns one closed outer quadrangle. Its surface sense and shell uses agree with the computed outward normal, and the ordered ring winds accordingly. Both uses of each edge are accounted for. The line carrier and its actual parameter interval resolve to the two authored endpoints. |
| Independent native measurements | Each native reopen reports the same eight vertices, twelve straight edge endpoints and six distinct plane/loop incidences. Its mass and centroid agree with the authored prism. The native receipt preserves support plane normals with either sign. Outward orientation is checked independently from the authored volume and the decoded face, shell and coedge sense. |

Edited volumes are 8200, 9200 and 9600 mm³. All three restored solids measure
8000 mm³. The same producer/atom pair `71/101` is present throughout. The
edited caches use rollback mark pair `8/2` and body timestamp 289. The
restored caches use `10/2` and timestamp 292. The paired configuration
stamp words are 1551 on the edited saves and 2101 on the restored saves.
These are observed groups. The [static source anchors](SavedBodyLoaderProbe.md)
bind the identifier producer and loader boundaries without establishing a
general timestamp or lineage rule.

## Cache controls and publication boundary

The wrong-cache tests replace only `Contents/Config-0-Partition` while
keeping the authored width-edited host. The foreign P04 Cut fails the
rectangular inventory. A restored sibling and a different edited sibling
fail the unique corner match. The edited sibling preserves the host's
atom/producer IDs, marks, body timestamp and configuration stamps. In all
three cases the production SDK retains the potentially useful raw geometry
and keeps its design body counts zero and its volume unresolved. All eleven
original P04 Cut controls retain their existing linked topology and mass.

The congruent replacement uses `Probe1Restored` as host and only the active
partition from `Probe2Restored`. The two archive and partition hashes are
different. The host partition SHA-256 is
`1865217d1273c2de970f02975a8a38e12dcab6ae8e1cb8d3fe1865a124d6c4e2`.
The replacement partition SHA-256 is
`76802523b7a128a51ba5db74d50961bf13f5bbaa4e54e0b4e45ead1da8667101`.
The congruent replacement passes oriented geometry, physically typed record
ownership, numeric IDs, rollback marks and observed stamps. Calculating the
stream digest certifies which bytes were read. In this experiment there is
no independently owned authored digest to pair with that calculation.
The result proves a limitation of the tested fields. Other configurations
and other potential persisted lineage members remain open.

A separately labelled source-derived prism could represent the validated
sketch and Boss geometry. Under the existing public body summary, filling
the counts or volume on a present unqualified partition would imply that
the retained raw B-rep describes that design body. Keep that summary
unresolved until the SDK has an explicit provenance contract for independent
derived geometry or a qualified physical cache association. This research
probe preserves both source evidence and the current SDK behavior. All six
positive samples use the same local Front support and positive direction.
Generalizing the gate needs native-saved reversed or rotated support
controls and the runtime comparison of the congruent transplant.

## Reproduce

Run the comparison with Python 3.14 and the trusted #121 checkout at
`9e622542ab662366a47eb45f7b4761c2e5682694`. The audit must still resolve
all six immutable archives and native reopen receipts. An independently
complete checkout supplies the P04 captures when the worktree is sparse.

```powershell
python -B re/solidworks/records/VerifyWarmSavedBossPrism.py --audit <frozen-audit> --reader <exact-PR-121-checkout> --fixtures <complete-fixture-checkout>
```

The comparison only reads the six original archives and the pinned
P04 controls. Substitutions remain in process memory. The retained replay
SHA-256 `d7b10ee1ea14c797ebfe7b15168eb2f09e55a02751ce72bec5c46da315ed0601`
reproduced across three Windows runs. The unextended saved-ownership
verifier also reproduced its previous result. To check the native
lineage boundary, keep the exact two congruent archive pins and record the
selected receive, atom lookup and actual installation before explicit
rebuild using the [native observation points](SavedBodyLoaderProbe.md#native-observations-still-needed).
Keep shape-equivalent geometry checks separate from the persisted cache
ownership decision and record any independently reached match field.
