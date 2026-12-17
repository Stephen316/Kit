# Include operation rules and repaired feature reads

Use the [retained registry command](RetainedRegistryReads.md) with the
operations, repair and draft workers present in CompletionSupervisor.json.
The command verifies the operation epoch, enabled plans, reader and repair
receipts before dispatch. It rechecks active rules before draining.
Fillet and draft comparisons require edited values and matching copy
spacing. More specific registered rules take precedence.

The unsupported list in Progress.json names retained recipes without a
reader. Any such recipe yields exit 3 even when individual comparisons
succeed. A recipe with a field reader can still have undecoded semantics.

Revision 54d59ac0b7 compared 192 rule and case pairs, 1382 archive
projections and 2388 fields without a hold at the observed checkpoint.
Mirror body remained unsupported. This was an intermediate checkpoint,
not a completed qualification or a production read.
