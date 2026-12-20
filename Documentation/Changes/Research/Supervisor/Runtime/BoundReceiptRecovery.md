# Recover receipt settlement after interruption

Resume the registry with the original allowance database and capture root.
Before writing each validated batch result the owner records the request,
charge time, expected receipt digest and outcome in `pending_receipt`.
The receipt includes the capture tool pin. The owner checks the written
bytes before settling the exact charge and removing its pending row in
one transaction. Startup repeats this check before retirement. Recovery
neither launches a capture nor grants a retry.

An unbound or changed receipt keeps its recipe held. A missing receipt
continues through the existing native lifetime and orphan checks. Older
receipts lack a prior binding and cannot be settled by this mechanism.
Invalid JSON can also block the final history scan. Preserve the evidence
for investigation.

The owner serializes pending marker removal with charge transactions and
checks the generation it saw before publication. The working reader checks
the history seal again after checking for pending work. Continue to run a
single registry owner.

In an offline process replay the writer exited after file close and before
settlement. Two restarts preserved the reported and rejected outcomes.
Changed bytes, truncation and a changed request all retained the charge.
A concurrent charge was blocked during marker removal. A reader interrupted
by an entire capture and drain refused its stale catalogue. The shutdown
and pending-history process replays also passed. No native capture or
conversion was qualified by these checks.
