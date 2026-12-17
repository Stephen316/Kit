# Sketch native output confinement

Sketch identity and creation-order captures construct their three output names
through a shared Windows output boundary. It requires a fully qualified existing
output directory and a single file name, rejects rooted or traversing child
paths and checks that the normalized path remains beneath the directory. It also
refuses existing reparse points in the directory chain and at the output target.
The existing output reuse and native process guards remain in force.

The boundary checks the filesystem before writing; they do not prevent another
process from changing the filesystem between that check and a later write. The
operator must retain exclusive ownership of the output directory.

A Windows process check compiles the boundary and writes the three real names,
then verifies rooted, relative, traversal and junction refusals. The complete
native collector also compiled against the registered exact-build interop in
compile-only mode without starting CAD. Native conversion acceptance is not
claimed.

Root qualification, filename characters and filename suffixes use separate
validation steps. After this split, the Windows PowerShell process check still
passed three real file writes and twelve invalid-path refusals. Hosted CodeQL
verification of the revised conditions remains required.
