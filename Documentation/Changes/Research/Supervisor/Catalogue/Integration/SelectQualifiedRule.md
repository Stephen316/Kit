# Select an independently checked field rule from a part

Use [QualifiedRead](../Scheduling/QualifiedFieldReads.md) without
`--slot` or with `--slot auto`. Supply the native build and original
frozen evidence store, baseline, validation report, part and unused
output file. Explicit slot requests continue to work.

The selector decodes the ordered feature tags and kinds with the pinned
reader. It sorts dimension kinds within each feature and ignores values,
display names and filenames. Each eligible rule needs two disjoint
training cases on the requested build. The structure must occur in both
and match exactly one eligible rule. Missing controls or an incomplete
validation roster stop selection. The resulting rule still passes the
existing disjoint native comparisons and source checks before publication.
The selection object records training case digests and structures.
These receipts cover only registered fields. They do not establish a
complete model or native acceptance.

[Real process evidence](../../../../../../re/automation/Acceptance/AutoFieldSelection/Evidence.json)
at 3c62750fbd covers renamed hole, move, scale and two-direction revolve
parts. All five scalar fields matched explicit reads. A second hole
read was byte-identical. An unrelated piston ring named like a hole,
wrong build, conflicting rule status, missing slot and stale baseline
each produced no receipt.
