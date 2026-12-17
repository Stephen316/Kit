# Pinned assembly component links

Offline SOLIDWORKS assembly research now loads component parts through the existing SDK reader.
Use the [pinned assembly command](../../../../Tasks/ResearchCommandLine.md#decode-committed-inputs) with an unused output directory.

The reader stages manifest-listed `.SLDPRT` and `.SLDASM` siblings from the selected assembly directory.
It checks each source against the pinned tree, blob, size, SHA-256, and prefix.
Case-insensitive filename collisions fail before publication.
The private directory contains only verified corpus bytes.
Original vendor paths and ambient files cannot supply a missing component.
The existing limits remain 256 sources, 1 GiB staged bytes, and 256 MiB per source.

Each linked definition retains its document ID, manifest path, format, configuration, and source hash.
`assembly_sources` records staged pins; `linked_sources` identifies documents actually loaded.
Missing parts retain the SDK diagnostic and unresolved-source flag when cached meshes permit inspection.
Missing nested mate sources still fail strict decoding.
Invalid pins, contradictory links, and mismatched active configurations fail without publishing output.

Every linked document retains `kit.research_read_status: unqualified`.
Nested assembly documents retain the SDK's deferred component markers.
The reader restores manifest paths before recomputing semantic hashes throughout the document graph.
Mesh digests also cover linked assembly documents without removing arrays from the document artifact.
See [the nested-path limitation](../../../../Gotchas/Research/Offline/PinnedComponentSemanticPaths.md).

Root `records`, `fields`, `unresolved`, and `counts` exclude linked documents, as declared by `counts_scope`.
Each `linked_sources` entry contains a whole-document digest, separate counts, and its unresolved evidence with document-relative paths.
The digest covers compact sorted JSON with ASCII escaping before receipt-only mesh filtering.
The document artifact retains all component fields and meshes.
This [bounded accounting](../../../../Gotchas/Research/Offline/PinnedComponentEvidenceBounds.md) preserves the existing artifact and receipt byte limits.

These links identify selected corpus bytes, not a measured match to the vendor's original referenced revision.
Portable completeness, full component semantics, and native conversion acceptance remain unqualified.
No vendor application runs in this offline workflow.

## Verification

The shared CLI compatibility cases verify independent-process replay, exact component hashes, retained guards, and corrupt component-pin refusal.
They use the existing complete-suite execution path.
Five assemblies produced identical document and receipt hashes across independent CLI processes on Python 3.14.6 and native Windows.
The larger engine links 41 part documents and four assembly documents, with 772 mates.
Its document is 258,705,570 bytes; its receipt is 90,408,473 bytes.
The exact missing turbo dependency remains a strict refusal.
The [research record](../../../../../re/solidworks/AssemblyLinks/README.md) retains hashes, source bindings, guard observations, and reproduction instructions.
`RecordReplay.py` compares two published collections and records their identity and hash evidence in a new report.
PR CI and merge-group acceptance remain separate requirements.
