# Populated configuration reads can precede writer qualification

The ordinary SOLIDWORKS configuration codec can read a populated inline ghost
manager and finish at the exact end of `Contents/Config-0`. Some ghosts have
source identifiers but no inline geometry. The separate ghost partition and
optional inline geometry belong to different owners.

A successful complete read preserves the individual row and original map.
Keep the populated-manager writer guard until its emitted configuration and
separate ghost partition have independent acceptance evidence. The exact P03
source and candidate exercise both complete reads and the current write refusal.

[Configuration reader evidence](../../../../Changes/Solidworks/Archive/Configuration/SolidworksPopulatedGhostRead.md)
