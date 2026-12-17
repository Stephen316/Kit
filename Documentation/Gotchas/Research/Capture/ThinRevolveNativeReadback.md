# Outward thin-revolution direction survives native readback

The authored outward thin-wall direction remains observable after SOLIDWORKS
saves and reopens the model. In the retained case, body bounds reached 12 mm
from the axis and `IRevolveFeatureData2.ThinWallType` returned 1. The previous
verifier expected 0 and rejected the corrected geometry at the feature-option
check.

Use 1 for the outward revolve recipe's oriented open profile. Keep the
independent geometry and feature checks in place. The
[retained witness](../../../../re/solidworks/authoring/ThinRevolveDirection.json)
records the baseline and unchanged rebuild.
