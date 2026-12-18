# Sheet conversion interop capability

The sheet conversion capture checks whether the selected interop assembly exposes the required conversion definition interface before building its source geometry. It reads the same fixed face, bend edges, rip sketches and thickness through that interface when available. Older interop assemblies that lack the interface stop the sheet conversion case rather than prevent other catalogue programs from compiling or accept incomplete evidence.

Verification used fresh Windows PowerShell compiler processes with installed interop versions 33.0 and 34.4, without launching SOLIDWORKS. Both compiled the combined capture source; the older version refused the capability and the newer version exposed all required members. Native conversion and reflection against an actual reopened feature remain unverified.
