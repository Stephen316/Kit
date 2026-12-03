# SDK fixture path arguments become CodeQL local sources

CodeQL's local threat model treats a test helper's `sys.argv` values as untrusted.
A helper invoked only by pytest can still introduce path-injection traces into the public SDK.
Wrapping those values in `Path` does not validate them.

Candidate `a6c5f1c6061b69fabb06827a24b32f465786baee` records four such traces from `RunAttrSdk.py`.
The paths reach alias checks, regular-file metadata and destination staging before native publication.

Keep this fixture launcher specific to its scenario.
Select the working directory in the parent test and use fixed source and destination filenames.
Accept only the supported format selector, and reject extra arguments before conversion begins.
Retain actual SDK processes and filesystem assertions instead of excluding test sources or weakening the path query.

The [repair and retained evidence](../../../Changes/Ci/Security/FusionQueueCodeqlContracts.md) distinguish test-driver constraints from production path behavior.
