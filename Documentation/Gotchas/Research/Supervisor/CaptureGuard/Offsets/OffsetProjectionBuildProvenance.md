# A qualified offset rule cannot attest a working file's native build

The retained strict working offset read reported the source archive
generation and source SHA-256. Its application version was empty even
though the independent native report identified SOLIDWORKS 34.4.1.
Copying the qualification build onto that source would turn evidence of
the test environment into an unsupported source claim.

Keep the qualification build and working source build separate. Replay
the exact qualified reader and typed start specification on the source
and retain the working source build as unattested. See the
[projection handoff](../../../../../Changes/Research/Inference/Offsets/WorkingQualifiedOffset.md).
