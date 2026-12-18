# Reuse unchanged conditional cut evidence

Set `p04_replay_cache` to an absolute, task-owned directory that persists
across working-file runs. The planner stores the complete validated P04
replay report after the first successful comparison.

On reuse, the planner checks the frozen rule, checkout, capture snapshot,
controller receipts, bundle hashes, checkpoints, and native measurement
hashes. It also checks the cached report against the historical measured
digest. The cache skips archive decoding. Each request still compiles
fresh proposals against its current exclusions and checks the capture guard.

## Retained process evidence

At revision `d77017f62149e0cf0309ae78ff06c52ab79fd047`,
the working P04 planner stored a replay of 650 blind and 65 through-all
saves in 36.86 seconds. A separate process reused the same report in
9.43 seconds. The replay SHA-256 was
`ba70af044b3a06b94005d759ceb54fd474cd560b1bfb31856e1a16ddeae9095d`.

A restart with one prior proposal excluded selected a replacement
without decoding the 715 saves again. The native hold remained active.
The planner refused altered bytes in a task-owned measurement copy.
It also refused an altered cached result with a recomputed cache hash.
No native calls or exposure updates occurred.

See the [working cut route](WorkingConditionalCutRoute.md).
