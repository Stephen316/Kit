# Retained sketch length comparison

`MeasuredSketchLengths.Project` checks length drivers of hash-pinned P03 and P04
working parts against their exact retained native sketch owner. It validates
source build, owner and parameter identity, stored scalar bytes and native
measurements. For a reader-unresolved parameter it can locate one owner-local
named native scalar and recover it only when the exact source's native dimension
agrees. `ProjectBatch` checks independent sources and holds failures separately.

This is source-specific evidence, not a generalized decoder rule or native
conversion acceptance. Unknown or unmeasured sources remain held. In offline
verification, two P04 probe parts matched four drivers each. A P03 probe
recovered an unresolved 0.1781097 m width and verified its height against the
retained native reopen. No native capture was started.
