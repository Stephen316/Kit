# A JSON geometry filter can hide a retained record

A Kit JSON source can carry a B-rep or tessellation payload separately from
its projected geometry. Filtering a lightweight inspection view omits both
the requested geometry and matching retained records. Conversion previously
gave that filtered view to the writer, so a writer could accept the source
without seeing the excluded record.

The Kit JSON reader records omitted payload roles before applying filters.
The shared writer registry refuses another target format when a filtered view
contains this marker. This also applies when you read and write in separate
SDK calls. The built-in Kit JSON writer can still export the filtered view.

[Filtered read behavior and process coverage](../../../Changes/Commands/Publication/JsonFilteredReadCustody.md)
