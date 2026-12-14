# A value-dimension array stores concrete point-distance subclasses

## Expectation

The `val_g2` array name and the extraction wrapper's `sgValG2Dim` argument can suggest that each saved object has that exact concrete runtime class. Reusing the one-geometry value-dimension body can also appear plausible.

## Observed behavior

A strict header read of the independently authored generation-19000 fillet control found `sgPntPntDist`, schema 1, at resolved offset 7410, with `ng2=2`. Exact-host RTTI proves that this class derives from `sgValG2Dim` and uses the same serializer. That serializer differs from the one-geometry body: its modern suffix has two entity-handle object reads, four unsigned 16-bit words, a plane reference and a vector. The loader also fixes one zero word to one at runtime; that is distinct from the original wire value.

## Workaround

Resolve the concrete native class and its inherited serializer before admitting it. Keep the saved-source/version gate, reject unproven subclasses and preserve original wire words. Do not copy a radial body, assume two 32-bit words, flatten object references, or turn the next unknown handle into successful decoding.

The measured scope and unfinished reference chain are recorded in [the change entry](../../../../Changes/Research/Readers/SolidWorks/PointDistances/SolidWorksSavedPointDistances.md).
