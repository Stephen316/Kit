# Face and surface normals can oppose

A planar sketch support has both the oriented face normal and the underlying
surface plane parameters. In the retained top-face and converted-edge captures,
the face normal is +Z, the plane normal is -Z, and the plane origin is at Z = 10 mm.
Comparing both normals to +Z rejects the intended support.

Check the outward normal on the face. Compare the surface plane normal up to
sign and verify the signed offset in the expected frame. Keep the native seed
owner and area checks.
[Offline replay evidence](../../../Changes/Research/Inference/Capture/SketchSupportAndEditCommands.md)
