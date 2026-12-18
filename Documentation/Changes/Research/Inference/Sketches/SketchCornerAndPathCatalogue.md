# Sketch corner and path catalogue

The qualification catalogue admits the written `sk-path`, `sk-chamfer` and `sk-fillet` recipes. It requests a native four-edge sketch path, an equal-distance 5 mm chamfer, and a corner fillet with a driving radius from 1 through 9 mm. The written fillet edit changes 5 mm to 8 mm. These recipes are qualification-only and do not establish production CAD support.

Reopened inspection checks the path's exact four segment identities, the analytical edge and arc geometry and enclosed area, and the fillet radius dimension's type and arc attachment. Existing checks also require the sketch and its dimensions to be owned and fully defined. Any mismatch remains a capture failure.

Verification in an isolated checkout compiled the complete capture program against the installed interop assembly without running SOLIDWORKS. An offline process compiled the three recipes, checked entity counts and analytical areas, checked that the radius edit changes geometry, and rejected radii 0 and 10 mm. Native creation, selection, solver behavior, editing and reopening have not been verified and require controlled capture evidence.
