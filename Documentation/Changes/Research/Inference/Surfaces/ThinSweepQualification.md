# Thin sweep qualification

The SOLIDWORKS qualification catalogue accepts the written `sweep-thin` case. It sketches the 30 mm path and 10 mm open profile on perpendicular planes and requests a one-sided 1 mm thin sweep. Reopened readings include the native profile and path selections, thin settings and solid faces. Independent checks require a 30 ? 10 ? 1 mm solid extending to +Z with volume 300 mm? and all six expected planar faces.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual native creation, side convention, source selection and reopening remain unverified; any mismatch fails qualification.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted the expected solid and rejected changes to profile, path, source identity, volume, side and thickness. The selection marks are described in the [sweep gotcha](../../../../Gotchas/Research/Recipes/Surfaces/SweepProfilePathMarks.md).
