# Bound automatic retries for rejected capture requests

At startup the registry checks the active and retired charge tables.
If both record a rejection for the same recipe, role and request digest,
a new capture tools revision alone cannot retire that recipe again.
The first tool change after a single rejection remains eligible.

Inspect the rejected role and its repair ticket. A deployed, unconsumed
repair covering the recipe can still release it on a later startup.
Outstanding charges and preflight holds still take precedence. Retained
charges count toward the active allowance. Other eligible recipes continue.

This limit applies to the whole recipe because retirement moves all its
receipts together. It does not compare exception text, distinguish causes,
or deduplicate different repair tickets. It also applies to infrastructure
errors recorded as rejections. Recovery within a native batch is unchanged.

A file-backed replay used two retained curve reports with a private SQLite
ledger and three capture tool revisions. The first change allowed a retry.
After a second rejection the next change and a reopened connection preserved
the charge. A scoped repair released the repeated request once. After another
rejection and restart only the independent control was selected. No native
process ran in this verification.

See [why a tree change can repeat a failed capture](../../../../Gotchas/Research/Supervisor/Runtime/CaptureTreeRetry.md).
