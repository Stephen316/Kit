# Independent handles can refer to the same source file

Two separately opened handles can still identify one regular file. Opening
a handle through a hard link does not give it separate backing storage.
Before the file identity check, a conversion could overwrite the original
through its output handle. Some platforms can instead refuse a path move
after the conversion has read the input and advanced its cursor.

Use handles backed by different files. Conversion checks regular file
identity through paths and open descriptors before it uses either object.

[Regular file handle checks](../../../Changes/Commands/Publication/RegularFileHandleAliases.md)
