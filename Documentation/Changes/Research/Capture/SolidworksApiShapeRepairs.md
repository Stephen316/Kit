# SOLIDWORKS catalogue API shape repairs

The capture builders record selected API variants, arguments and marks in
`authoring_api_calls` on new baseline or variant observations. The builders
check the returned feature and native definition before proceeding. The
existing offline checks continue to validate parents, geometry and reopened
state.

| Class | Construction and readback | Live capture requirement |
| --- | --- | --- |
| Reference planes | Check ordered marks, the 50 percent edge point and the resolved plane transform. Set a model-space pick on the positive side of the cylinder before tangent insertion. | Confirm the perpendicular plane passes through the edge midpoint and the tangent plane resolves to positive X. |
| Slots | Use the named creation modes. For the three-point mode, accept the recorded arc type alias only with the intended spine center, endpoints and through-point. | Confirm all four slot sketches, including the upper semicircle for the three-point mode. |
| Solid boundary | Use a single marked sketch pair and documented global influence for the base and cut routes. | Confirm `NetBlend` creation, both source profiles and the expected solid geometry in each mode. |
| Combine | Use fresh native bodies and the C# example's marked selection route with null explicit operands. Read the stored operation and operand identities. | Confirm add, common and subtract use the intended body roles and volume. |
| Chamfer | Share direct insertion and read back the angle or ordered distances. Keep the two edge-distance slots evidenced by the retained measurements. | Confirm edge and vertex readback and the patch seed face geometry. |
| Symmetric tolerance | Set the active configuration using `SetValues2` and check its reported magnitude, including the unavailable-minimum state. | Confirm both the ordinary and alternate display-unit saves reopen with the same magnitude. |
| Thin sweep | Create a typed thin definition with the marked sources, one-direction wall and recorded thickness. | Confirm a native `Sweep` and the 1 mm wall on the intended side. |
| Cut sweep | Check the profile, path and cut mode separately. Preserve the outward face normal check and accept either normal sign for its underlying geometric plane. | Confirm the sketched-profile mode, top-face path and owned semicylindrical cut. |

The retained registry measurements pass full offline replay for all four
tolerance captures and the one cut-sweep capture, including their saved-file
checks. There are no retained measurements for the three-point slot, solid
boundaries or thin sweep. Native confirmation of the changed builders is
pending.

[Capture guide](SolidworksReferenceGeometryBuilders.md) ?
[Failure classes](https://github.com/TryUniCAD/Kit/blob/research/failure-classes/FailureClasses.md)
