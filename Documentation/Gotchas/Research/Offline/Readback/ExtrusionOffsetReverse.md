# Extrusion direction and start offset have separate signs

The retained offset-start case with reversed depth on the front plane kept
a positive offset. The XZ control exposed a reversed depth and a negative
offset. Using the primary reverse flag for both values would shift the
front-plane profile to the wrong side of its sketch.

Compare depth direction with the native reverse-direction flag and the
sketch normal. Compare the signed start offset with the native
offset-reverse flag independently.
[Retained extrusion readback](../../../../Changes/Research/Offline/Readback/CatalogueExtrusionReadback.md)
records the comparison scope and evidence.
