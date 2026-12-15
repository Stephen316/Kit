# Initialization charges and PE provenance

Expected behavior: every provider launch has a persistent charge, and each sealed handle retains the source that establishes its relationship.

The first owner-trace implementation saved initialization only after REA returned. A failed provider therefore left no charge. It also labelled a PE-derived class handle with the current Ghidra dossier identifier, so a later slot query claimed the wrong provenance.

The host now saves a signed pending initialization before launching REA, retains a failed state, and refuses another initialization in that store. Operators must retain failed stores when accounting for the complete attempt. PE-derived class handles use the immutable PE root-snapshot evidence identifier, including subsequent slot queries.

The independent-review process regression uses a rejecting protocol provider and retained cached facts. It checks persistent failure, refused retry, sealed class provenance, follow-up receipt provenance and preservation of the original attempt. It launches no analyzer and establishes no new format semantics. See [the revision-bound proof](../../../../../../re/automation/OwnerTrace/Acceptance.json).
