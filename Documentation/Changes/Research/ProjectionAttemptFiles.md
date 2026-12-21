# Retain saves from rejected private cases

Run [the reserved scorer](ProjectionScoring.md) with the original completion after the private owner confirms all writing has stopped. Use the same exposure store on every replay. The controller may complete while individual cases fail verification. In that case the scorer retains the [verified sibling bundles](ProjectionRejections.md) and checks the only native attempt against the completed session, job, generation, fingerprint and input digest.

The scorer reconstructs the configured paths and batch manifest. It scans only the two expected baseline files per scheduled part under that attempt. It keeps whole-file hashes even if resolved-stream decoding fails. Replaying picks up late writes and retains earlier identities. A broken attempt binding leaves the bundle exclusions intact and reports the missing evidence. A failed cohort never receives a comparison score. Keep the affected data private and investigate missing, redirected, oversized or unrecognized files before using the store again.

## Verification

A Windows process replay used a local copy of the training checkpoint, an intercepted native batch and the actual worker packaging, controller ledger and score command. At `96619487f7` the scorer excluded six bundled saves and missed both unbundled files. At `d4a0a3157a` an incorrect session kept those six exclusions. Restoring the binding retained all eight archive hashes, including two synthetic malformed files, and six resolved streams. Restart reproduced the same exclusions. Replacing a failed save added its new digest without losing the previous one. Removing the launch record blocked scoring. No native application, private validation input or vendor acceptance was involved.
