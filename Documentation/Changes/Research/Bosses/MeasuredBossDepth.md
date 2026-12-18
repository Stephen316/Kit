# Measured retained boss depth

`MeasuredBossDepth.ProjectMeasured` compares the owner-local `depth_mm` scalar
of an exact retained P04 working source with the native measurement for its
corresponding boss. It also checks exposed, disjoint P03 controls with varied
depths and the same family, schema, operation, termination and scalar name.
The comparison is limited to family 320 and does not infer a `D1` mapping or
project the family 458 cut. The result is a source-specific native field match,
not a published rule or a complete native application acceptance result.

Offline verification used a retained P04 source and four exposed P03 controls.
The source boss scalar and native depth both measured 0.01 m on build 34.4.1;
the four controls had distinct input depths. A different build was rejected.
No native capture was started.
