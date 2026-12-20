# Fixed parabola capture variations

The SOLIDWORKS research catalogue adds `parabola-focus-3` and `parabola-focus-7` as separate fixed sketch recipes. Each uses an XY apex at the origin and endpoints at x = -10 mm and x = 10 mm. The focus is 3 mm or 7 mm along +Y, and the endpoint height is computed from the parabola equation. The existing `parabola` recipe remains the 5 mm control. Run the existing catalogue capture and checker with the new recipe names as separate cases; the unit variant remains available for each.

These cases are fixed geometry controls, not driving dimension edits. Their different curvature supports correlation but does not itself establish a decoder rule or held-out qualification. Neither CAD conversion acceptance nor vendor execution is established by this change.

The recipe descriptor supplies the fixed focus to the compiled profile and expected geometry. The original frozen parabola program retains its original profile shape and legacy focus.

Offline verification accepted a retained frozen baseline case unchanged, compiled all three recipes against the candidate written specifications, confirmed distinct source pins and empty edit lists, and evaluated their expected entity coordinates and arc lengths. A Windows PowerShell process compiled the full authoring source set with the staged C# files against the installed SOLIDWORKS interop assemblies. The C# configuration validator accepted all three compiled cases and the retained frozen baseline, and rejected fixed-focus values of 0 mm and 101 mm. No SOLIDWORKS process was started. Native authoring, rebuild, checker, and replay remain unverified.
