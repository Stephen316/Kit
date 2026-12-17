# A live guard retains its imported deployment

## Expectation

Changing a deployment JSON file changes the host selected by an already running guard.

## Actual behavior

The combined guard reads deployment data once at startup.
Its cohort preparation also hardcodes the serial host path.
A deployment edit alone cannot enable parallel capture.
Replacing the Python source on disk does not replace the live interpreter state.

## Workaround

Prepare the guarded host-selection patch and hash-pinned deployment separately.
Use a custody-verified stopped-guard handover before installing them.
Preserve live native owners, original launch baselines and refill counters.
Do not replay a previous incident's adoption receipt.
Keep the live guard unchanged when that handover cannot be established.
The [change entry](../../../../Changes/Research/Operations/ParallelCaptureHost.md) describes the candidate and its acceptance limits.
