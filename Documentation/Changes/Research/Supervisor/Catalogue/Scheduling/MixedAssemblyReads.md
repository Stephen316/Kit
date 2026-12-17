# Mixed SOLIDWORKS assembly and qualified part research

Run `python -B re/automation/InferenceGrid/Authoring/SuperviseResearch.py CONFIG`
in the existing clean completion supervisor checkout. Use a new private
output directory and the normal pinned, settled guard. Alongside
`field_reads`, add an `assembly_reads` object with the following keys.

- `root` points to a separate trusted checkout containing the pinned
  assembly CLI reader from #665. Install KitCli in the supervisor environment.
- `revision` is the full Git SHA of that checkout.
- `manifest_sha256` pins its re/automation/Corpus.json.
- Optional `assets` selects distinct exact manifest paths. Omit it for all
  native SLDASM assets. Missing or unknown paths cannot authorize a read.

Assembly work runs one CLI process at a time alongside the part queue.
Each source has its own attempt identity. Two offline reads must agree on
document and receipt bytes. Keep both CheckingAssembly first-read evidence
and Assembly output with the Verified marker and Attempts.json. Only use
the document identified by a research worker in Supervisor.json. Inspect
the adjacent receipt for unresolved data. A refused assembly has a private
log and leaves the remaining queue eligible. Reopening the same job checks
both copies and holds unchanged interrupted or refused work.

## Measured boundaries

At 0fe3ecc950 one supervisor run published five documents from six pinned
assemblies and four field projections. The missing turbo subassembly and
a deliberate part digest mismatch stayed held. Each assembly document
matched the separate #665 replay and each part receipt matched #667.
The larger engine linked 45 documents and 772 mates. At 2432b411c9
the full assembly restart rechecked five pairs without another CLI call.
A separate interruption probe recovered the marker, then refused a changed
document. Incorrect manifest, checkout and asset probes refused dispatch.
See [revision and receipt evidence](../../../../../../re/automation/Acceptance/MixedSupervisor/Evidence.json).

Assembly documents retain unresolved records and unqualified semantics.
This workflow does not establish a full part decode, portable completeness,
vendor loadability or native conversion acceptance.
