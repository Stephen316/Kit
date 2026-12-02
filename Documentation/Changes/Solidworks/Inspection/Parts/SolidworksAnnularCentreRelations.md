# SOLIDWORKS annular sketch centre relations

The public SOLIDWORKS part reader exposes the actual centre point shared by
two qualified annular sketch circles. For a saved local fixation, it returns
one fixed-point relation with that point as its operand. For a saved Origin
coincidence, it returns one coincidence relation with separate shared-centre
and fixed external proxy points. The existing entity IDs remain stable.

Use the ordinary SDK full or design-only read, or `kit decode`. The two
source circles report the same centre entity ID in the SOLIDWORKS-specific
`solidworks.center_sketch_entity_id` attribute. The typed logical provenance
points to the actual archived operand handles. The Origin proxy includes
its native point slot, feature owner and ghost ID. The attribute describes
source ownership and can be preserved in document JSON. Consumers need
SOLIDWORKS-specific handling to use it as an editable circle-centre link.

The reader checks the local part and ghost owner before resolving the
referenced Origin feature and its point. It preserves the independent
annular circle and radius projection when a centre branch falls outside
the qualified cases. Closed profile chains and shaded-region selection
retain their respective meanings. The change does not add writer admission.

The tracked D19 regression passed full and design-only SDK reads,
document JSON round trips and a fresh CLI process. The [pinned discovery
and held-out ownership comparison][centre-proof] covers the separate
Origin and local fixation variants. The public verifier passed both SDK
modes, document JSON and fresh CLI across all four pinned baseline and
restored saves. The research comparison also verifies reference rejection
with four foreign-owner controls.

[centre-proof]: ../../../../../re/solidworks/records/AnnularCentreOwnership.md
