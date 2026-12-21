# A sketch ID on an input feature does not identify a sketch parent

An extrusion can carry the ID of its profile sketch. Treating every
existing curve input with a sketch ID as a competing sketch blocked all
18 projection saves because the seed extrusion owns a profile.

Check the input's native feature type and bind the actual sketch to its
document and timeline identities. Keep the seed input. The [working
comparison](../../Changes/Research/WorkingRelationships.md) also refuses
to add a sketch if a different sketch is already an input.
