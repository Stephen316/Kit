# Capture sketch relation operands in API order

Use the sketch identity capture and verifier with the discovery manifest. Inventory version 3 records the current entities
and definition entities in separate lists. Keep the order returned by each
API. The compatibility field `operands` mirrors the current list.

Each observation records its API stage. A failed entity read leaves a gap at
its original position. A failed call, a null result and an observed empty list
have different statuses. Correlation version 2 accepts older inventories
without inferring missing definition observations. A local ID match requires
one entity in the same measured owner scope. A synthesized origin cannot
supply that proof.

Offline compilation passed. The process smoke exercised ordered observations,
gaps and synthesized origins. Native observations and archive ownership remain
unverified.

The legacy correlation smoke passed four scenarios. Ordered validation passed
26 protocol checks. The historical admission proof predates this collector.
Correlation rejects version 3 until an independently verified capture and
source inventory establish a new revision pin.
