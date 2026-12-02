# SOLIDWORKS saved Front blind boss body ownership

A strict SDK read can attach a supported vendor-saved Front-plane closed
line-loop blind boss to its actual active solid partition. The reader
joins the configured atom, producing feature and partition's typed
body attributes before it assigns the design-body identity. The public
body keeps both the configured atom and partition provenance.

The existing generic read and retained raw payload remain available when
that join fails. This change covers source body linkage and live profile
and depth reads. Source writing and optional document state have separate
qualification requirements.

Five disclosed saves, a design-only read and the independent P04 source
passed the expected offline checks. Three partition-only replacements
were refused by the typed ownership path. [Research and reproducible checks](../../../../../../re/solidworks/records/SavedFrontBlindBody.md)
