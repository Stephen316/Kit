# Protect conversion input opened through separate file handles

SDK conversion refuses independent input and output handles that refer to
the same regular file. It also checks a path paired with an open handle in
either order. The check compares the operating system file identities before
reading the input or staging output. Hard-linked paths can refer to the same
file even if the handle names differ.

The check uses an operating system file identity for a regular file with a nonzero inode. Fileless
streams and objects without a usable descriptor keep their normal read and
write behavior. Separate source and destination objects backed by different
files can still convert. A standalone `write_document` call receives an
in-memory document and remains available for an explicit destination.

The before-change SDK overwrote a stored editable Fusion input when given
two handles to that file and when given an input path with an output handle.
A handle-to-path case on Windows reached staging and advanced the input
cursor before the operating system blocked publication. Process coverage
checks each ordering, hard links, a standard temporary file wrapper,
unchanged bytes and cursors, and distinct output controls.

[SDK conversion guide](../../../Tasks/ConvertDocument.md) ·
[Process coverage](../../../../tests/Convert/Api/InputAlias/InputAliasTests.py)
