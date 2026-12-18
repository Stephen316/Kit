# Assembly file reference IDs are local to each XML document

## Expectation

An assembly's `swFileRef` number can be compared directly with a candidate part's file ID to establish a dependency match.

## Observed behavior

In the retained two-part assembly, the assembly references its two files as IDs 6 and 9. Each candidate part's own Features XML uses local file ID 3. Their creation times, configuration fields and modification stamps match their respective assembly definitions despite those differing IDs. The archive container file ID is a separate field and must not be substituted for either XML ID.

## Resolution

Resolve each `swFileRef` within its own XML document before comparing the saved metadata. Treat matching metadata as provisional consistency, not proof of the exact native revision. The [cross-check](../../../../Changes/Research/Inference/Assemblies/AssemblyDependencyMetadataCrossCheck.md) records the source-bound observation and its limits.
