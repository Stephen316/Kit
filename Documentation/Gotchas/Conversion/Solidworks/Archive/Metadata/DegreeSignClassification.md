# A corrupted degree literal can silently classify angles as lengths

The keyword parser checked a corrupted multi-character representation of the degree sign. Real declarations such as `90°` and `32.73°` did not match it and fell through to length classification. The raw scalar still had the expected numeric value, so value-only checks missed the wrong unit and ownership consequences.

Match the actual Unicode degree sign and verify the resulting kind, unit, native scalar and measured owner through the existing CLI pipeline. Preserve the numeric and replay assertions rather than changing them to accept a length. See the [classification repair](../../../../../Changes/Solidworks/Archive/DegreeSymbolClassification.md).
