# A projected line can pass despite the wrong height

The registry compared a native line with a planar line using only x and y.
Changing one endpoint's z by 5 mm left the comparison passing. A missing
transform had supplied an identity frame for a spatial sketch.

Check the same observation's feature tree and dimensionality before comparing
geometry. The generic collector omitted the flag in 640 reopened observations.
Each had one matching ProfileFeature and a captured transform. The dedicated
relation collector can omit the transform for explicitly planar measurements.
Keep those two paths distinct. Hold spatial observations even when their
projection happens to match.
