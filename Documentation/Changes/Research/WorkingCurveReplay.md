# Inspect the working sketch and curve replay

Run the strict working reader as usual. A typed reference curve with a
bound sketch triggers the [document copy check](ProjectionDocumentReplay.md).
Look for `relationships.neutral_replay` under the document in
`Output/Documents.json`. Results.txt shows the copy digest or hold reason.
The runner leaves document.json unchanged and discards the in-memory copy.

`validated_copy` means the neutral model validated and differences stayed
within the allowed sketch supports, support metadata and timeline inputs.
The check covers all typed fallback sketch supports in that document.
The result includes the strict and candidate [document digests](../../Gotchas/Research/WorkingSourcePathDigest.md)
and transformation hash. The existing strict checkpoint binds this evidence
to the source, reader configuration and runner revision. A held copy
remains a research finding. The curve suffix is unread. A working file
alone does not identify a projection operation or establish native accuracy.

At `13b1254863`, reader `2db4199026dc3` processed 18 exposed projection
saves. After aligning only source paths, every strict document and candidate
digest matched the corresponding measurement-backed replay. All 18 strict
reads were reused on resume. Altering one candidate digest without updating
the checkpoint fingerprint caused exactly one reread and restored the
original checkpoint bytes. Nine conflicting comparison controls held.
This tests accidental damage and restart, not authenticity or independent
validation.
