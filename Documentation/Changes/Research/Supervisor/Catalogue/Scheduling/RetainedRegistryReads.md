# Automatically read registered fields from retained SOLIDWORKS saves

Run the following command from a clean research checkout with its Python
environment and an unused output path.

```sh
python -B re/automation/InferenceGrid/Authoring/DecodeRegistry.py CONFIG NEW_OUTPUT
```

CONFIG is the absolute CompletionSupervisor.json path beside the guard
snapshot and worker settings. Use a drained capture snapshot, registered
rules and one pinned SDK. Four offline processes compare saved parts with
independent native observations, including changes to switches and driving
lengths. The SDK supplies already owned lengths alongside recovered ones.
No vendor process runs. The recovery reader now returns a source digest.

Inspect Progress.json and the individual source and rule receipts. A held
comparison exits 3 after independent work finishes. A changed registry or
source pin invalidates the run. Only use a drained report. Counts include
multiple projections of the same archive and are not counts of unique files.
Replaying discovery cases is not independent qualification.

Revision 82aea8df3b compared the first 304 rule and case pairs in a retained
run, yielding 2315 archive projections and 4399 field comparisons with no
holds at that checkpoint. The full run was still in progress. This covers
registered projections and P01/P02 lengths, not full feature reconstruction.
