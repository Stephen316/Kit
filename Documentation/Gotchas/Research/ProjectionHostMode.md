# A host mode digest alone cannot establish batch readiness

The original projection staging fixture accepted a host containing only
`verification_mode`. The Windows worker also requires installed executable
and interop paths. A valid digest of an incomplete host still fails before
measurement. Use the [batch preflight](../../Changes/Research/ProjectionHost.md)
and retain its disabled staging record. Recreate incomplete synthetic
fixtures in disposable stores and leave real reservations intact.
