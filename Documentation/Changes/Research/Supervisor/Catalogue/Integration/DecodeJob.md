# Supervised SOLIDWORKS document job

SW-AUTO-PIPELINE above #700. From the clean automation checkout run

```sh
python -B re/automation/InferenceGrid/Authoring/DecodeJob.py \
  --revision "$RUNNER_SHA" --reader "$READER" --reader-revision "$SDK_SHA" \
  --manifest-sha256 "$CORPUS_SHA256" --guard "$GUARD" --snapshot "$STATUS_SHA256" \
  --output "$UNUSED_DIRECTORY" --asset "$MANIFEST_PATH"
```

Use a trusted paired reader checkout and interpreter with KitCli installed.
Supply the reviewed hash of Status.json in a settled guard directory with
no pending batches. The job writes a digest-named config beside Status.json
and creates the output directory. Repeat the same arguments to revalidate
and resume. Use another unused output after changing pins or selection.

Repeat --asset for native manifest paths. Omission selects all native SOLIDWORKS
parts and assemblies. Planning follows resolved component references recursively.
The existing supervisor owns paired reads, component checks, retries and holds.
No capture or model is launched. Documents.json maps source paths to relative
directories with document.json and receipt.json hashes. Check Supervisor.json
for settlement and the matching index hash before use. Exit 3 preserves holds
including unresolved reader findings. Exit zero only describes research checks.
Neither exit authorizes conversion.

[Process evidence](../../../../../../re/automation/Acceptance/AssemblyCoverage/DecodeJob.json)
uses a separate offline snapshot copy. One requested assembly expanded to
two parts. Both links matched. The first run and restart returned the same
index and exit 3 for 583 unresolved findings summed across receipts. Negative
checks rejected four invalid inputs and a modified paired document.
Full-corpus execution of this entry point remains unverified.
