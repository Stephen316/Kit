# Inter-frame face reference

The [connected wire probe](ProjectionWirePaths.md) now checks the two ordinal lists and the count surrounding the component references. The 26 and 20 byte gaps below describe the earlier single-edge probe.

Inspect `curve_geometry_probe.face_alias` in the [wire replay](CurveWireFrames.md).
The probe continues the private map from the inherited atom experiment.
It replays the component array, then checks a second local component in the
138-byte gap. Its face must refer to the exact array occurrence. A chooser
entry for the same cap is a distinct object.

The 92-byte reading assumes no intervening allocations in skipped bytes.
The first 26 and last 20 bytes of this gap remain unread. Keep the alias
held until the surrounding serializer and allocation sequence are verified.
Neither face selection nor curve ownership earns validation credit.

At `5c0655b` with reader `2db4199026dc3`, two training runs agreed on all
18 saves. The conditional references resolved to local object 329 or 340.
All 108 mutations failed across opposite cap, same-cap chooser, part,
component class, return and generation changes. Existing case results and
projection reviews stayed unchanged after excluding the new diagnostic.
No native capture or independent evaluation ran.
