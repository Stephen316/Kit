# Linked component hashes include resolved paths

## Expectation

Pinned assembly replays produce identical documents and receipts in different private directories.

## Observed behavior

The SDK retains resolved component paths in definitions and computes semantic hashes for linked documents.
Replacing displayed paths and recomputing only the root hash leaves nested semantic identities dependent on private staging locations.
The SDK also leaves nested assembly component loading deferred.
A linked assembly document therefore does not prove that every nested part was loaded.

## Resolution

Restore manifest paths across the serialized graph.
Validate each loaded document against its staged pin and each definition against its linked document.
Retain deferred and missing-source markers.
Mark every document unqualified, then recompute semantic hashes from children to root.
Compare both artifacts across independent processes.

The [component-link change](../../../Changes/Research/Readers/Assembly/PinnedComponentLinks.md) records the scope and verification limits.
