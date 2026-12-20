# Pierce definition operands

SW-AUTO-PIPELINE ? PR #749

Replay the normal SOLIDWORKS relation measurement with the catalogue checker. For a pierce with owner observations, verify both current points and the ordered definition line and point. Require direct sketch owners, scoped IDs, matching same-reading references, the fixed support's separate relation, feature ancestry and measured geometry. Missing observations cannot turn two points into a line. The historical line and point route remains available only without owner observations.

Batch 8759224abca884e6 supplied measurement SHA-256 `492534d7ce407214cf1eecc7d9dde15d74df3f2c628e711b2a00f80e110b3470`. The configuration and all three saved archive digests matched. Full offline replay returned both baseline saves and the inch variant. The baseline passed and 15 altered readings failed in separate processes, including wrong owner, swapped slots, invalid reference encoding and incorrect length.

The comparison uses direct measured ownership within each reading. Reference tokens remain opaque. A consistent substitution with other well-formed bytes cannot be detected from token equality alone. Replay does not resolve references through SOLIDWORKS, map identities into archive objects, change charged history or establish conversion acceptance.
