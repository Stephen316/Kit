# Fetch pinned history outside the default branch

Expected behavior: a full checkout provides every pinned source used by acceptance fixtures.
Observed behavior: queue run 46264727335 could not read an unmerged historical source after its implementation reached main through squash delivery.
The path existed in GitHub's contents API for that exact commit, but the checkout lacked the commit object.
The source commit was not an ancestor of main.

Fetch the exact immutable commit explicitly before reading its source.
Keep the original checksum verification and detector rejection controls.
Do not add shallow boundaries to the full history scan.
A clean Git process probe reproduced the missing object and passed the original controls after the fetch.
See [the repair receipt](../../../Changes/Review/QueueAcceptanceEvidence.json).
