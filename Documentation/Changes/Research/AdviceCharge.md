# Projection decision accounting

Use [projection advice](ProjectionAdvice.md) with a limited cumulative authorization.
The supervisor and standalone command share the same reservation check. When multiple
training pairs require judgment, the command binds the original charge number, kind,
schema, timestamp and authorization digest together with the authorization journal
before invoking the provider. Later calls may consume the remaining allowance.

Keep the shared ledger intact. On restart a missing journal, changed reservation or
legacy binding without the digest holds that context for reconciliation. Never clear
the folder or move to another ledger to trigger a replacement call. Deterministic
choices still bypass the model. The binding assumes trusted storage and cannot
authenticate an independently rewritten ledger.

## Evidence

A Windows process replay at 423c08d8 reproduced the [accounting gap](../../Gotchas/Research/AdviceOrdinal.md)
using a local executable stand-in and two synthetic unresolved choices.
No live provider or native capture was involved.
