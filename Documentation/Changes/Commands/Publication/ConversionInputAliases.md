# Protect conversion input paths and streams

SDK conversion checks the identity of its input and output before it reads the
source or stages the output. It refuses the same filesystem path and paths
that identify the same existing file. This covers lexical aliases, symbolic
links, and hard links. The CLI uses the same identity check and retains its
source file and size checks. Format selection still uses the supplied names.

SDK conversion also refuses the same stream object as both input and output.
Separate streams, in-memory input bytes, and overwriting a different output
remain available. A separate `write_document` call writes an in-memory
document to the destination you select. Its source record is provenance.

The pinned before-change SDK replaced the input bytes while converting a
stored editable Fusion history back to Fusion through a path alias. It also
changed the buffer when one mutable stream supplied both inputs. Process
coverage checks linked and lexical forms, both public conversion entry
points, and a distinct occupied destination. Strict readback of that output
preserved the typed model apart from the source record. Application acceptance
requires separate native measurements.

[SDK conversion guide](../../../Tasks/ConvertDocument.md) ·
[Process coverage](../../../../tests/Convert/Api/InputAlias/InputAliasTests.py)
