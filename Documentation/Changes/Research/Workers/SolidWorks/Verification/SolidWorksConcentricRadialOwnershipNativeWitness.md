# SOLIDWORKS concentric radial ownership native witness

SOLIDWORKS 34.4.1.1011 authored, rebuilt, saved and reopened a
concentric sketch and blind boss. Each case used three fresh owned
processes and two healthy stock checks. The measured inner radius,
outer radius and depth each responded to independent edits, saved
reopens, and restoration. The smaller and larger circle geometry and
the dimension attachments identified the radial owners.

The discovery rules were frozen before reading the held-out request.
The held-out source shifted the sketch center and reversed the circle
creation order. Native segment IDs then switched radial roles. The
dimension attachments still followed the actual inner and outer arcs
through the edits and reopens.

A separate annotation bracket used the byte-pinned final restore
from discovery. Moving the outer radius label by (+2.5, −1.25, 0) mm
and restoring it left the inner label, outer radial driving value and
active arc attachments intact. Both native saves fresh-opened and
rebuilt with the expected text and geometry.

These measurements use vendor-authored sources on one native build.
The evidence carries no SDK, Kit writer, or public conversion qualification.

[Case, control and archive pins](../../../../../../re/solidworks/measurements/2026/ConcentricRadialOwnershipNativeWitness.json)
