# Rounded sketch labels can mask a retained scalar

A strict P03 read can report a sketch width as unresolved even when its record
contains one owner-local named native scalar. In a retained source the displayed
label rounded the dimension to 178.11 mm while the native scalar and fresh native
measurement both reported 178.1097 mm.

Do not promote the rounded label to the underlying driver. A source-specific
comparison can use the bounded named scalar only after verifying its owner, bytes
and exact native measurement. This observation does not establish a portable
rule for unmeasured sources.
