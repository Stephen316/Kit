# ROT release can interrupt a diagnostic receipt

The passive ROT observer is expected to publish its observation even if cleanup of one acquired COM object fails. `Marshal.ReleaseComObject` can reject an object that is not a valid COM wrapper. If that exception escapes a cleanup block, later releases and receipt publication are skipped.

Release each acquired object independently, retain the exception type and HRESULT, and publish those errors with the observation. The attachment process probe exercises the release boundary with a non-COM object and also checks a real registered ROT marker. It does not start SOLIDWORKS or establish native capture acceptance.
