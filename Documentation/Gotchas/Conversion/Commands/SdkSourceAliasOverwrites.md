# A different path string can still name the conversion source

Before the shared identity check, SDK conversion could replace its own input
through the same pathname or a symbolic link. A hard-link destination could
be replaced and detached from the input. Passing the same mutable stream in
both roles also changed the original stream bytes.

Give conversion distinct input and output files or stream objects. Enabling
overwrite permits replacement of a separate output file. Use the supplied
filenames for format selection and compare resolved file identities separately.

[Alias behavior and process coverage](../../../Changes/Commands/Publication/ConversionInputAliases.md)
