# Sketch-hole end records extend past the feature name span

The SDK's native feature range for a simple `moSketchHole` ends at the nested sketch's name. Treating the range as the complete feature body misses the hole's `moEndSpec_c` object. The SDK's `termination_code` was `0` in all 40 retained reads, including eight native through-all controls. One metric pair ended the indexed feature range at `15137` while the actual end records started at `23847` and `23873`.

Resolve the end record through the source archive's graph class map and check its feature and stream boundaries. Read the stored `f0c` value for both endings. Use a typed blind depth object to check the blind branch, and require an explicit through-all end value before treating the missing depth object as valid.

[Loader boundaries and retained comparison evidence](../../../../../Changes/Research/Workers/SolidWorks/Operations/SketchHoleEndSpecification.md).
