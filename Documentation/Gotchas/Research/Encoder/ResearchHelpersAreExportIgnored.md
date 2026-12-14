# Research helpers are excluded from Git archives

## Expectation

Explicit research file paths can appear to include those files in `git archive`.

## Actual behavior

The repository's export attributes exclude the research tree even when archive arguments name an individual helper.
The offline writer snapshot therefore lacked its pinned constructor wrapper and failed its namespace import.
The real container failure is retained in `D:/KitRuns/ReaderWriterProbeDebug20261207/stderr-fixed-root.txt`.

## Workaround

Keep ordinary production snapshot exports unchanged.
Read the approved constructor and prepared-input helper blobs directly from the pinned Git object and place them at their exact snapshot paths.
Do not export the research tree or its capture data wholesale.
