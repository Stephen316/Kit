# Radial revolve profile construction axis is not a typed line

A retained radial rectangle revolve sketch has four typed nonconstruction
lines and a fifth native construction line, but the strict reader exposes some
construction entities as `native` rather than typed lines. Treating every
entity as a decoded line would either reject the real profile or invent an
axis binding. The provisional revolve rectangle geometry candidate checks the
four measured boundary edges separately and leaves the construction axis,
dimensions and constraints unestablished until separately supported by evidence.
See [revolve rectangle geometry](../../../Changes/Research/SketchRevolveRectangleGeometry.md).

The retained reader and newer working reader differ: the latter can expose a
typed construction line, while the former leaves the retained training cases
opaque. [Revolve sketch dimension learning](../../../Changes/Research/SketchRevolveDimensionBindings.md)
therefore holds construction and axis linkage until the representation is
compared against source-bound native evidence under the same reader.
