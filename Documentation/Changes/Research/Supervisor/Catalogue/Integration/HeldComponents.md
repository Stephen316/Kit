# Recover held assembly component placements

Run [assembly coverage](AssemblyCoverage.md) with both part_reads and
assembly_reads using the same reader and corpus. For held assemblies the
supervisor compares two native component scans. It records occurrence IDs,
parent definition IDs, configurations, visibility and suppression flags, and
owner-local transforms with translations in millimetres. Each available part
is checked against the paired standalone receipts and active configuration.

In Dependencies.json, standalone_parts maps native definition IDs to verified
document paths relative to the original supervisor output directory. A paired
occurrence has a matching definition and configuration. It does not imply
world placement, mate resolution or publication of the parent assembly.
Keep the original output tree with the report.

Two full [retained audits](../../../../../../re/automation/Acceptance/AssemblyCoverage/HeldComponents.json)
agreed on every assembly entry. All 49 available V8 part definitions matched
paired documents, accounting for 339 of 367 local occurrences. The 13 paired
occurrences under the missing turbo retain that local owner. A configuration
mismatch held the affected part. A changed second document was rejected.
The coverage command returned 3 with the V8 still held.
