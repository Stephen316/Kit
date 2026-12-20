# Hold scalar projections during native capture

The registry writes `ScalarExposurePending.json` before committing a capture
charge. Working-file reads still decode documents, but the history check
holds scalar projection while this marker exists. Keep it with the ledger
across stops and restores. Resume the same registry under its single owner.
Only a completed drain that published the history, profile and summary and
found no outstanding charge removes the marker.

An offline multi-process replay used a fixture scalar, a retired receipt
and an unreported part. The history check refused projection after charge,
after interruption before active profile replacement and after a drain with
an outstanding charge. Once settled, the same source yielded zero candidates
instead of one. The scan included the unreported part and excluded the lock
file. A separate stop and restart smoke preserved the existing ticket and
added no charges on restart.

Use an updated owner and working reader together. Older pinned readers
ignore this marker. The check applies at projection admission and cannot
recall an already admitted read. Files removed before reconciliation may
remain unknown. This evidence establishes no native conversion acceptance.
