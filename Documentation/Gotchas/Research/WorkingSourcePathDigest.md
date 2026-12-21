# Working and byte-input document digests can differ

A working read records the file path in the source field. The byte-input
reader can use another path for identical source bytes. The neutral JSON
digests then differ even with identical geometry and references.

For [working copy replay](../../Changes/Research/WorkingCurveReplay.md)
first verify the same archive digest and reader revision. Verify each
document's original digest before comparing copies with only the source
path aligned. Preserve the originals and refuse any other discrepancy.
On 18 exposed saves at `13b1254863` this accounted for both strict and
candidate digest differences.
