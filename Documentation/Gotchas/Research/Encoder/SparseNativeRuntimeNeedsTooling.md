# Sparse native runtimes need the tooling package

## Expectation

A runtime containing production code and automation entry points can appear sufficient for a desktop reader-writer batch.

## Actual behavior

The first combined runtime batch failed before native launch with `ModuleNotFoundError: tooling` while importing `Solidworks.py`.
The constructor imports the separate `re/tooling` package.
The complete tracked package is approximately 1.5 MiB and belongs in the runtime closure.

The failure is retained in `D:/KitRuns/ContinuousReaderWriter20261207/Batch000001.log` at combined source `721836ed414557a29627b83e037b43de7ab3777f`.
After population, import and source preparation passed on Windows without native launch.
That preparation evidence is `D:/KitRuns/ContinuousReaderWriterPreparation20261207/Preparation.json`.

## Workaround

Include the complete `re/tooling` tree in sparse continuous and candidate runtimes.
Preflight the real desktop batch imports before admitting native work.
Preserve the original failed batch and its source revision.
