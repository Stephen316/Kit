# Select a reader and writer

## Purpose

Identify an adapter before a conversion.
Use explicit format identifiers when a path or stream cannot identify the intended format.

## Before you start

- Complete the [installation procedure](Install.md).
- Identify the source file and intended output format.
- Keep the original file unchanged.

An adapter catalogue describes registration and declared capabilities.
It does not prove vendor acceptance for a particular file.

## Procedure

1. Read the installed reader and writer catalogue.

   ```sh
   kit formats
   kit formats --json
   ```

   In a repository environment, use `uv run --frozen --no-default-groups kit formats`.
   The CLI reports reading and writing separately.
   An input suffix does not necessarily identify an available output suffix.

2. Read the registered adapter metadata when integrating through Python.

   ```python
   from convert import available_adapters as ListAdapters

   for AdapterData in ListAdapters():
       print(AdapterData.format_id, AdapterData.aliases, AdapterData.extensions)
   ```

3. Match the input to a registered reader format.
4. Match the destination to a registered writer format.
5. Read the format-specific limitations.
6. Record the chosen identifiers with the conversion request.

Expected result: the request identifies the intended source and destination formats.
If more than one writer matches a stream, supply `destination_format` explicitly.

## Registered format identifiers

| Identifier          | File suffix               | Reference                                                                    |
| ------------------- | ------------------------- | ---------------------------------------------------------------------------- |
| `solidworks.sldprt` | `.SLDPRT`                 | [SOLIDWORKS adapter](../Reference/Adapters/Solidworks.md)                    |
| `solidworks.sldasm` | `.SLDASM`                 | [SOLIDWORKS adapter](../Reference/Adapters/Solidworks.md)                    |
| `freecad.fcstd`     | `.FCStd`                  | [FreeCAD adapter](../Reference/Adapters/Freecad.md)                          |
| `catia.v5`          | `.CATPart`, `.CATProduct` | [CATIA adapter](../Reference/Adapters/Catia.md)                              |
| `fusion.f3d`        | `.f3d`                    | [Qualified Fusion adapter](../Changes/Fusion/Adapter/FusionPublicAdapter.md) |
| `interchange.json`  | `.json`                   | [JSON adapter](../Reference/Adapters/Json.md)                                |

The discovery result from the installed revision takes precedence over this table.
`AdapterInfo.version` identifies the adapter implementation version, not a supported vendor file-version range.
Capability categories do not establish complete feature semantics or editable conversion acceptance.
Use the format reference and revision-bound evidence for those claims.
Each catalogue entry has one primary `format_id` and can have additional `aliases`.
The SOLIDWORKS entry uses `solidworks.sldprt` as its primary identifier.
Its `aliases` field contains `solidworks.sldasm` for assemblies.
Discovery does not return a separate entry for that alias.
The SOLIDWORKS entry reads parts and assemblies. Its bounded writer accepts `.SLDPRT` destinations for supported parts with matching offline measurement evidence.
`.SLDASM` remains an input format. See the [measured part requirements](../Changes/Solidworks/Construction/SolidworksMeasuredPartPublication.md).
The Fusion entry is registered for reading and writing, with `f3d` as an alias.
Its strict route accepts qualified graphs, not arbitrary Fusion documents or neutral models.
`strict=False` explicitly selects the older partial reader, whose output the qualified writer refuses.
Read the [qualified Fusion contract](../Changes/Fusion/Adapter/FusionPublicAdapter.md) before selecting that route.
For qualified read-only Fusion documents, [public JSON can retain material resource folders](../Changes/Fusion/Adapter/FusionMaterialFolderJson.md).
The earlier [research import restriction](../Changes/Fusion/FusionResearchImport.md) is historical.
Use the [roadmap](../../Roadmap.md) and [backlog](../Maintenance/ConversionBacklog.md) for remaining coverage and ownership.

## Selection behavior

The registry can probe input content.
A filename suffix helps selection but does not validate the complete file.
For output paths, the suffix normally identifies the writer.
For output streams, an explicit identifier avoids ambiguous writer selection.

Do not rename a file to imply another format.
Do not treat a probe confidence value as a lossless-conversion result.
Use [result evaluation](InspectResult.md) after the write.

## If the task fails

| Symptom                                 | Action                                                   |
| --------------------------------------- | -------------------------------------------------------- |
| No reader matches                       | Confirm the source type and registered format identifier |
| More than one writer matches            | Set the explicit destination identifier                  |
| The suffix conflicts with content       | Obtain the correct source file                           |
| The format is research-only             | Use the documented research workflow outside production  |
| An adapter exists but rejects a feature | Record the feature and structured error                  |

Stop if the intended format has no registered production adapter.
Do not add a vendor-runtime fallback to the conversion path.

## Sources

- [Public discovery](../../src/convert/api/ApiAvailable.py)
- [Writer selection](../../src/convert/adapters/registry/RegistrySelect.py)
- [Adapter discovery](../../src/convert/adapters/registry/AdapterDiscovery.py)
