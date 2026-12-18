# Cut sweep qualification

The SOLIDWORKS qualification catalogue accepts the written `sweep-cut` case. It builds the pinned block, places the 40 mm path on its top face and a diameter-4 mm profile on YZ, and requests a sweep cut. Reopened readings include the native profile and path selections, supporting face, sweep settings and cylindrical cut face. Independent checks require the specified semicylindrical removal, solid centroid and volume of 8000 ? 80? mm?.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native creation, source selection, cut geometry and reopening remain unverified; any mismatch fails qualification.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted the expected cut and rejected changes to profile, path, source identity, volume, support and cylinder. The profile and path selection marks are described in the [sweep gotcha](../../../../Gotchas/Research/Recipes/Surfaces/SweepProfilePathMarks.md).
