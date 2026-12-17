# Capture pool pauses stop open attempts

## Expectation

An operator expected a capture-pool pause to block the next claim while the current native attempt drained.

## Actual behavior

The pinned supervisor passes paused pools to each running session during its supervision loop.
A pool pause stops that pool's active sessions and settles them through the retry path.
It can consume the attempt budget without completing the active native case.

The Run11 incident recorded retry settlements shortly after pause writes at 12:27:49Z and 12:42:23Z on 2026-12-10.
The capture job exhausted its attempts.
Its earlier expiry at 12:24:12Z preceded those pause writes and is a separate outcome.
These observations must not be reported as a successful drained batch.

## Workaround

Require zero open attempts and zero SOLIDWORKS processes before writing a capture pause or stopping an owner.
Hold the shared oracle mutex and recheck both conditions immediately before the action.
If a new claim appears, leave its owners unchanged and wait for the next boundary.
A guard-only configuration handover can retain the catalogue process and adopt its exact identity after restart.
It does not need a capture-pool pause or a catalogue-tree stop.
Preserve the original retry and expiry accounting.

See [supervisor stop and pause behavior](../../../../Reference/Research/ResearchSupervisor.md#stops-pauses-and-stale-leases).
