# Extend surface qualification

The SOLIDWORKS qualification catalogue accepts the written `surface-extend` case. It builds the separately pinned 40 ? 20 mm planar seed sheet, selects the x = 40 mm edge, requests a same-surface extension of 10 mm and edits the typed distance to 20 mm. Reopened readings include the defining edge and seed, extension settings and resulting sheet boundaries. Independent checks require areas of 1000 and 1200 mm? and the exact rectangular boundaries.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native creation, mode code, selection, edit and reopening remain unverified; any mismatch fails qualification. The written linear-extension variation remains unsupported.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted both distances and rejected changes to distance, source identity, boundary and mode.
