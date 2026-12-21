# A pinned private checkout can still change a verifier dependency

At 09a75dd5eb a disposable private checkout added a newline to
`CheckSolidReads.py`. The three directly checked sources stayed unchanged.
Staging accepted the checkout and queued a disabled job because the
private receipt matched its own revision.

Use [version 6 capture dependencies](../../Changes/Research/ProjectionDependencies.md)
to compare both trees. A clean Git status alone also misses line-ending
conversions. Two controller files had CRLF bytes despite LF blobs in the
Windows replay. Use an isolated checkout with automatic conversion disabled
and verify the actual roster with ReadSolidPins. Preserve the original tree.
