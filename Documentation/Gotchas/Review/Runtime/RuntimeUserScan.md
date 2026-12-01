# Trivy ignores the runtime container user

The review workflow starts its container with `--user` set to the runner's UID, so the image might not seem to need its own user.
Trivy `DS-0002` reads only the `Dockerfile` and fails when the image has no non-root `USER`.
`DS-0026` also fails a one-shot batch image without a `HEALTHCHECK`.

End the image with a non-root `USER` after root-only setup, and declare a health check that exercises the pinned client.
Keep the runtime `--user` override as well.
See [the repair](../../../Changes/Review/Runtime/ReviewRuntimeScanFindings.md).
