# Windows projection advice events

Follow [supervised projection advice](SupervisedProjectionAdvice.md) with the
operator-approved executable, settings and limited allowance. Keep live
dispatch disabled until the separate isolation and authorization gates pass.

Only the projection transport requests JSON events. Keep stdout in
`ProviderEvents.jsonl` and stderr in `Provider.log` in the private ledger.
The supported protocol requires four newline-terminated objects within
one MiB on read. Require one thread start, one turn start, one completed
agent message matching the structured answer and one turn completion
with integer token counts. Extra items, reported tools and other event
layouts hold the charged decision. The request retains the event digest,
protocol version and reported usage. Restart verifies these before reuse.
Preserve incomplete or older records without retry or retroactive editing.

This checks the reported events after exit. It cannot prevent execution,
prove the provider reported all activity, or bound disk writes during
execution. See [the final answer limitation](../../Gotchas/Research/AdviceFinalAnswer.md).
