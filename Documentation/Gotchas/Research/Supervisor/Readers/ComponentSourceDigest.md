# Standalone and linked part digests differ by source context

The standalone reader starts with a memory source and adds its research
marker after computing the SDK semantic digest. The assembly reader
canonicalizes component paths and recomputes the digest with the marker.
Direct comparison of serialized document hashes therefore rejected the
first 14 observed links even when their feature and geometry fields agreed.

Check the original standalone digest in its original context. For comparison
only, bind the pinned path in memory, retain the unqualified marker and
recompute the semantic digest through the same SDK. Compare every field
through the linked reader's canonical serialization. Do not edit the saved
document or infer portable semantics from equality.

[Measured component comparisons](../../../../Changes/Research/Supervisor/Catalogue/Scheduling/PinnedPartDiscovery.md)
