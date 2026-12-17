# Batch prerequisite pins need an earlier output

## Expectation

A case earlier in a native batch can supply a later case's pinned input.

## Actual behavior

[Batch preparation](../../../../../../re/automation/CaptureTools/Catalogue/SolidWorks/PrepareBatch.py) requires a fresh output directory and writes every configuration and its hash before native execution. The native batch then executes all cases in each phase. A file that the first phase has not saved cannot be copied or hashed during preparation. Case ordering alone does not supply those bytes.

## Workaround

Capture the prerequisite separately first. Supply its existing absolute file path to batch preparation, keyed by recipe and case identity, or in the prerequisite entry. Preparation checks the neighboring configuration and receipt against that identity and the file hash, then copies and pins the bytes. A path and hash alone do not prove case identity. This check does not independently establish native acceptance; cross-job scheduling and acceptance remain separate work.
