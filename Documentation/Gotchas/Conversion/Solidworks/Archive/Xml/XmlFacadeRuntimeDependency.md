# Hardened XML imports need a runtime dependency

The queue's DUO107 policy flags standard ElementTree parser, serializer and parse-error imports, even when a particular serializer call only emits typed nodes. Use the documented `defusedxml.ElementTree` interface for parsing and its serializer alias. Node construction remains separate. Retain the native XML framing and byte comparisons rather than changing output formatting to silence the diagnostic.

Having `defusedxml` only in the developer dependency group is insufficient: a clean SDK wheel installation lacks that group. Declare the pinned library as a project runtime requirement, keep its real public aliases in the type stub, and verify an installation without developer packages. Do not suppress the scanner or rely on the developer environment to supply production imports.

The [saved-part XML safety repair](../../../../../Changes/Solidworks/Construction/Metadata/SavedPartXmlSafety.md) records the failed candidate, exact byte comparison and clean installation check.
