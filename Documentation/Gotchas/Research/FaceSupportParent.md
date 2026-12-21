# A producer link can coexist with a fallback sketch plane

A pattern sketch can list its extrusion as a feature input while the
strict sketch still points to a principal plane selected by stream order.
The retained circle centers on the extrusion cap can lie off that plane.
The producer alone cannot distinguish the cap from another face.

Inspect the [embedded face candidate](../../Changes/Research/FaceSupportProbe.md).
Use the oriented face normal separately from the underlying plane's
parameter direction. Preserve the hold until the support and placement
are independently bound. Do not infer the remaining origin dependencies
from the circle center.
