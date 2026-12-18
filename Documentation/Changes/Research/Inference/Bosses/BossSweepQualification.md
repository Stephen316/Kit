# Boss sweep qualification

The SOLIDWORKS qualification catalogue accepts the written `sweep-boss` case. It sketches the 30 mm path and circular profile on perpendicular planes, requests a new-body sweep and edits the driving diameter from 4 mm to 6 mm. Reopened readings include the native profile and path selections, sketch geometry and driver, sweep settings and solid faces. Independent checks require the written cylinder bounds, end faces, axis and volumes 120? and 270? mm?.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native creation, source selection, edit and reopening remain unverified; any mismatch fails qualification. The written twisted-path and arc-path variations remain unsupported.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted both diameters and rejected changes to diameter, path, source identity, volume and twist.
