# Waiting application jobs do not prove a live catalogue launcher

## Expectation

An operator expected the original catalogue launcher to remain alive while capture jobs waited for a CAD session.

## Actual behavior

The original Run11 launcher ended after its first capture expiry at 12:24:12Z on 2026-12-10.
Its last progress record showed no active workers, no queued jobs, 24 completions, and nine jobs waiting for a CAD session.
The configured supervisor idle interval was eight seconds.
Waiting application jobs did not keep that launcher alive.
The guard recorded its exit and launched a successor catalogue process at 12:25:23Z.
The original launcher identity therefore became stale while the guard itself remained alive.

## Workaround

Refresh the guard's current launch receipt before preparing adoption.
Verify the latest launcher PID, parent, creation time, and exact command through WMI.
Preserve the original per-launch completion baseline and controller attempt accounting.
Honor the no-progress rule if a later launch exits without another completed job.
Do not replay an earlier launcher identity or infer custody from waiting application counts.

See [supervisor idle behavior](../../../../Reference/Research/ResearchSupervisor.md#commands)
and [capture pause behavior](CapturePauseAbortsOpenAttempts.md).
