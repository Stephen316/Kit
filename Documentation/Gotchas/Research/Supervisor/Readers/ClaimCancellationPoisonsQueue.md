# A cancelled claim can poison queued reader requests

Expected: cancelling one active claim stops its owned decoding work while unrelated live queued claims remain eligible.

Observed: the catalogue reader killed its shared process and retained `cancelled` for its entire lifetime. Every subsequent live request failed with `resident reader stopped after an active claim was cancelled`. Restarting the outer catalogue invocation recovered service, but healthy claims could exhaust their attempts before that restart.

The reader owner now replaces the stopped client before the next live request. The mailbox identity stays fixed so clients that already read `Endpoint.json` can validate responses. Actual decoder PIDs remain in result evidence and cancelled process identities remain in the lifetime report. Rechecking the next claim after initialization prevents a replacement from executing work abandoned during startup.

Use a fresh source revision for future invocations. Do not edit pinned running checkouts, rewrite settled controller rows or reset attempt counters. A new offline decode produces separate evidence and does not restore the old job's acceptance history. See [the change and process verification](../../../../Changes/Research/Readers/Sessions/ResidentClaimRecovery.md).
