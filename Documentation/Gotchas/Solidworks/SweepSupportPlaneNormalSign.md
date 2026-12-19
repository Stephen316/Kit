# Sweep support surface and face normals can differ

The sweep cut in g2 batch `a38d1d0a1a0d35c6` reports the top face normal as
positive Z and the underlying plane normal as negative Z, at the same
10 mm elevation. Checking both vectors as outward normals rejects that saved
part.

Verify the oriented face normal and its owner. Check the underlying plane
normal up to sign and verify its elevation separately.
