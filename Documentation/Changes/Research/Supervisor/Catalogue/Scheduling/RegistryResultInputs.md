# Registry qualification result inputs

Registry qualification stores each learned result under an input digest instead of
an owner commit. The digest includes the pinned reader revision, the learning and
registry Python sources, each role receipt, and the bytes of its referenced native
archives. Changing C# capture builders alone does not invalidate existing results.
Legacy revision-keyed results are recomputed because they do not carry these input
pins. Changed or missing evidence cannot reuse a cached result.

The owner publishes `Summary.json` after loading plans, then schedules learning on
one background worker while capture batches proceed. Completed receipts awaiting
learning appear as `pending result`. The owner waits for scheduled results before
publishing its final drained or stopped state and creating final repair tickets.
This cache does not establish native conversion acceptance.

## Verification

An isolated Windows replay used copies of the registry receipts, their referenced
files, and the allowance ledger with the pinned reader. A fake capture boundary
started a ten-case first batch in 4.819 seconds, with 102 recipes marked pending.
The previous synchronous path took 193.229 seconds with the same copied receipts
and ledger, simulating a change to the owner revision with unchanged learner inputs.
A zero-budget replay qualified a copied recipe, reused its result after changing
only the owner revision, and recomputed it after its receipt changed. No native
capture was launched and these checks do not establish CAD acceptance.
