# A native method signature can look like a decoder failure

The helix and composite rejections in batch `194b49bd6f6e68fa` included
`SolidWorksCapture.ReadReferenceSegments(IFeature Owner, ...)`. The
case-insensitive phrase `feature owner` matched inside the signature.
Both tickets entered the reader repair class even though native
measurement failed before the reader could run.

Use the registry stage to exclude the reader class on capture and charge
failures. Inspect the active `Classes.json` before using any ticket file.
Older per-recipe files may remain on disk after their entries leave the
index. An unindexed ticket does not establish that a repair is queued.
