# Extra point records in scanned wires

The [projection wire replay](../../Changes/Research/ProjectionWirePaths.md)
found extra point records on all twelve three-segment saves. Their ids
can differ across repeated saves. Counting every scanned row as a path
vertex would reject the connected chain or introduce unrelated points.

Follow opposite fins and reciprocal vertex references. For multi-edge
diagnostics, report all unused point ids as `unresolved_point_rows`.
Their meaning remains unknown. Preserve the stricter single-line check
and keep the entire multi-edge result outside acceptance.
