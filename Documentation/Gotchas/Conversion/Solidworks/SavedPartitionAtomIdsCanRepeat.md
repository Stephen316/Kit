# Saved partition atom IDs can repeat

A native edit and its restored sibling may retain the same atom and last
modifying feature IDs even when their geometry differs. Replacing only the
edited part's active partition with the restored partition preserves atom
101 and feature 71. The replacement still decodes, but its volume is
8000 mm³ instead of the edited part's 8200 mm³. A different edit retains
both marks and both archive match words as well as these IDs, but its
volume is 9200 mm³.

Keep the partition separate from the public design body until the actual
saved owner and geometry agree. The existing named-body check also needs
the kernel's `BODY_MATCH` attribute. The observed saves omit that attribute.
[Exact source and substitution evidence](../../../../re/solidworks/records/SavedBodyOwnershipEvidence.md)
