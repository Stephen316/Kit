# Assembly output can omit components

A strict read of a detached assembly returned a document with unresolved
native records and missing component sources. Preserve the document and
surface diagnostics as holds. Supply the containing project folder for
component lookup. The detached assembly smoke run reported both conditions.
