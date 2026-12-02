# Windows measured staging selects the actual output locator

The measured line-loop publication smoke exercise mutates each receipt
and writes through both the staged file API and a caller-owned stream.
On Windows, staged output uses the actual absolute file location,
including its folder. A temporary folder differs from the original
measured locator even if the caller passes the original locator in the
option map.

The file route therefore refuses at exact archive matching before it
can inspect a failed control, a missing reopen or an invalid native
state. Use the same mutations through a stream with the measured locator
to exercise those lifecycle checks. Use the exact measured target
directory for the positive fresh CLI run. Neither path requires access
to SOLIDWORKS during publication.

[Guarded measurement exercise](../../../../re/tooling/sw2026/CheckMeasuredPartWriter.py)
