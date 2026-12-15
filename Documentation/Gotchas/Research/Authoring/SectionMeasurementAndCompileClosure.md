# Section measurement and compile closure

## Expectation

The standalone configured capture entry point compiles the complete shared capture implementation, and malformed native section measurements produce the intended bounded diagnostic.

## Actual behavior

The inherited standalone entry point omitted the catalogue program sources and owner needed by its partial capture class. A Windows PowerShell process using the installed interop assembly failed compilation before starting CAD. Both capture implementations also indexed the first section value while constructing an error message for an empty array, raising an indexing exception instead of the intended invalid-measurement diagnostic.

## Workaround

Compile the same complete catalogue program closure as the reference collector. Validate the section length before reading its status and require finite area and centroid values. The [vendor contract](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDocExtension~GetSectionProperties2.html?format=P&value=) defines an exact discrete success status of zero. The consolidation repair preserves finite successful measurement values and rejects null, non-array, empty, short, failed and nonfinite results. Historical native receipts remain bound to their original source revisions; these process checks do not establish native acceptance.
