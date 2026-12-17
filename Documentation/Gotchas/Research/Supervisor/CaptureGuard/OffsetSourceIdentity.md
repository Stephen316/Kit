# Offset recovery needs the source digest

Challenge readback checks each projection against its original archive.
The earlier RecoverLengths worker returned fields and the rule digest but
omitted source, so a valid offset-start read could not satisfy that check.
Use a newly pinned recovery worker that hashes the exact bytes it decoded.
Existing worker revisions remain unchanged. Preserve source verification
when replaying any retained recovery proof.
