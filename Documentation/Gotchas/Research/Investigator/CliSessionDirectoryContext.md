# Explicit input filtering does not cover CLI directory context

Expected: sanitized JSON input excludes private paths from the complete model request.

Observed: a model CLI can add its working directory as session context.
The first five investigator decisions used a private run directory.
Their explicit inputs were sanitized, but exclusion from implicit provider context remains unverified.

Run the model CLI from a generic filesystem root.
Keep absolute output and schema paths local to CLI file handling.
Supply source and evidence only through the typed broker.
Bind each charge to the exact input bytes and output-schema hash.
Retain the earlier calls and disclose their narrower privacy evidence.
