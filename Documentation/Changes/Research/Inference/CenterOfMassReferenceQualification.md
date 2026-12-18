# Center-of-mass reference qualification

The SOLIDWORKS qualification catalogue accepts the written `ref-com` case. It builds the pinned 40 ? 20 ? 10 mm block, inserts a center-of-mass feature and a center-of-mass reference point, and edits the driving block width to 60 mm. Reopened readings include the typed reference point, feature types, driving width and independent solid geometry. The checks require point coordinates (20, 10, 5) mm before the edit and (30, 10, 5) mm afterward, along with the corresponding block volume and bounds.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native creation, typed point access, edit and reopening remain unverified; any mismatch fails qualification.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted both widths and rejected changes to the point, driver, volume and feature type.
