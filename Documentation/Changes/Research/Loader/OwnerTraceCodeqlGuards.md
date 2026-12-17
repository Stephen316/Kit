# Owner-trace query guards

The owner-trace Ghidra script rejects an odd number of row arguments before building a result. It checks for a missing function explicitly before reading its name when no import name is available. These guards preserve the fixed query contract and do not infer new format semantics.

Operators must prepare a new source-bound configuration before running the changed script. Existing configurations pin the earlier script bytes and must continue to reject a changed source. Historical process and analyzer evidence remains bound to its recorded hashes in [the acceptance record](../../../../re/automation/OwnerTrace/Acceptance.json); it has not been rerun for this change.

The original CodeQL artifact for PR 608 head `50565e344de0e993fd32e8da54156c42e9af9bf6` reported two blocking Java findings. See [the guard gotcha](../../../Gotchas/Research/Workers/SolidWorks/OwnerTrace/RowAndFunctionGuards.md). Current-head CodeQL and a fresh Ghidra process run are required to establish their respective results.
