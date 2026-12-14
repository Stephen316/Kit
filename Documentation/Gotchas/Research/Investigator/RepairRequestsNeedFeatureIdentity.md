# Repair requests need native feature identity

Expected: the investigator selects a pending repair that corresponds to its acquired evidence.

Observed in the live resumed controller: it gathered movement evidence, then selected an opaque repair handle that belonged only to scale. The host refused the unmatched gap, but the queue omitted owning features and reproduced gap handles. Generic error guidance did not identify the required replay. Broader source inspection also did not satisfy the original approved-module boundary.

The pending queue now includes owning feature IDs, currently reproduced gap handles and reusable acquisition IDs. A missing replay returns `failure_replay_required` with owning features. Missing approved source context returns `source_context_required` with the original module list. These responses reserve no provider call. Applicable acquisition receipts survive a controller-only routing upgrade when ancestry, intake and all research/decoder source dependencies remain unchanged. Other changes require new evidence.
