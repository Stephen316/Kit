# Loft pair qualification

The SOLIDWORKS qualification catalogue accepts the written `loft-boss`, `loft-cut` and `loft-surface` baselines. Each builds the two specified profile sketches, with the cut starting from the pinned block. Reopened readings preserve both sketches, their feature parents and the resulting body geometry. Solid lofts additionally record their native loft profile identities, guide count and tangency controls. The surface route uses feature parents and independent geometry because the documented surface loft type has no exposed feature data interface.

The independent checker requires the exact profile lines, planar faces, expected vertices and bounds, plus analytic volume and centroid for solids or area for the surface. The checks reject unsupported variations and mismatching evidence. These research captures do not establish production CAD acceptance.

Verification: all three cases compiled in fresh processes against installed interop without launching SOLIDWORKS. Synthetic process receipts accepted the expected geometry and rejected changed vertices, profiles and source identities. Native creation, selection, profile constraints, native controls and reopened geometry remain unverified.
