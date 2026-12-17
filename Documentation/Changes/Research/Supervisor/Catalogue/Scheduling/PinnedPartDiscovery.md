# Pinned part discovery and assembly component comparison

Run `python -B re/automation/InferenceGrid/Authoring/SuperviseResearch.py CONFIG`
in the clean completion supervisor checkout. Use the existing settled
guard and an unused absolute output directory. Set `part_reads` to an
object containing the absolute `root` of the #665 reader checkout, its full
Git `revision` and the SHA-256 of re/automation/Corpus.json in
`manifest_sha256`. Omit `assets` to read every native SLDPRT. Supply a
list of distinct manifest paths for a subset. This uses the existing
offline session protocol, without any native application calls.

Two separate reader processes check the same source. Only identical
receipts and documents with the selected source, SDK and manifest pins
reach research status. Inspect Parts.json for each source and token.
Open Part-<token>/First/document.json together with receipt.json. Retain
Second for revalidation. A held source must stay out of any downstream
selection. An interrupted read with both outputs can recover without
another read. Incomplete evidence stays held. Resume using the same
configuration and output directory. Investigate Parts.log before changing
an input that stopped making progress.

With `assembly_reads` configured against the same checkout and manifest,
ComponentChecks.json compares every available linked part to its
standalone document. It verifies the original semantic digest, projects
the canonical corpus path in memory, recomputes the SDK digest and
compares the full compact sorted JSON digest. The files are unchanged.
This checks references in published assemblies only. Inspect the other
workers for missing assemblies and failed sources.

## Verification

At e07a45a8e9 the 58 native parts produced identical document and receipt
pairs, also matching the earlier 7beff9a44c process run. The supervisor
rechecked the five paired assemblies from #669 and matched 65 linked
documents to 41 unique standalone parts. The unresolved turbo dependency
stayed held. Three recovery inputs covered unchanged, interrupted and
corrupted pairs across two restarts. Changed reader revision, bad manifest
and invalid selection stopped before dispatch and refused unchanged retry.

The [revision-bound evidence](../../../../../../re/automation/Acceptance/PartDiscovery/Evidence.json)
records 21,442 unresolved observations across the parts. Retained native
records, opaque data, operation semantics and native acceptance remain
open. These sources do not cover the full feature catalogue.
