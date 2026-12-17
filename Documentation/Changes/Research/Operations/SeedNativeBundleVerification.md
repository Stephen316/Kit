# Seed native bundle verification

Seed admission and installation replay each scheduled SOLIDWORKS case against the checkpoint bound to its job, host, source dependencies and native binaries. The verifier reads the checkpoint without creating evidence directories. It recomputes native acceptance and compares the case report and archive manifest with the published content-addressed ZIP and its members. Installation performs the same replay under custody before creating its archive.

Run `CheckRetainedNative.py RUN SOURCE UNUSED_SCRATCH` from the boundary tools to replay an accepted historical batch offline. It needs the original capture paths, source checkout and host binaries. Historical evidence exercises the verifier. Candidate qualification requires the candidate's own canary and both six-case seeds.

Offline replay accepted a retained 12-case batch and refused missing, empty, changed and exchanged bundles and wrong source pins. Deployment fixtures verified that changing the last bundle of either six-case cohort after seed prevents installation before archive creation or runtime mutation.
