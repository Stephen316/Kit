# A local face array does not establish its parent field

In 18 exposed reference-curve saves a 289-byte array candidate starts
282 bytes after the counted sketch prefix. The component and face readers
can consume it and match a cap on the preceding extrusion. The skipped
bytes include another class definition. Continuing the original allocation
counter at the array would assign unsupported indices to nested objects.

Use the [isolated probe](../../Changes/Research/CurveFaceProbe.md) only to
compare earlier references. Keep both gaps explicit and never reuse the
observed distances as parsing rules. Establish the enclosing field and
allocation sequence from the loader and compare independently measured
[face selections](../../Changes/Research/ProjectionOperands.md) before
attributing a target face.
