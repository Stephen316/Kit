# SOLIDWORKS annular first-body operation

The SDK and decode CLI now project the measured ordinary forward annular
Boss as a Create operation. The resolved feature's only modeled input
is its actual profile. Its output roster points to the exact inherited
configuration atom, which identifies this Boss as its producer and has
no body input. The reader keeps the native operation code and the saved
Merge request separately. It also exposes the declared end-record span
that owns the request and identifies the configured output atom.

D19 stores the Merge request enabled. The native discovery and held-out
baselines and their restored saves store it disabled. All five represent
creation of their first and sole configured solid. Disjoint profiles
and construction arcs stay outside this projection.

The selected profile region and cached partition linkage require
separate evidence. This change does not add writer admission. The
original rectangular P03 creation and P04 cut compatibility reads are
covered in full and design-only modes. See the [saved annular read
evidence](../../../../../re/solidworks/records/ConcentricSketchOwnership.md).

The tracked D19 SDK and CLI process tests exercise the enabled case.
All sixteen full SDK, design SDK, JSON round-trip and fresh CLI results
on the four native-authored discovery and held-out archives preserved the
disabled request and the Create effect. Canonical verification JSON plus
LF has SHA-256
`8dc3e4577641fae776fd26026a64c0adbc9df29364059aaacd460a31e47cf2dd`.
