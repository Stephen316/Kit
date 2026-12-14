# Process fixture arguments carry no path ownership

## Expected behavior

A disposable child only opens files in its test fixture directory.

## Observed behavior

The catalogue and admission child harnesses accepted an output directory from the command line.
Resolving that directory checked its location without establishing the harness's ownership of it.
Both hosted Python CodeQL checks flagged the resulting file operations, including calls inside the shared phase fixture.

## Workaround

When the parent and child need the same files, launch the child with the pytest-owned directory as its working directory.
When only the child uses the files, let that child allocate and clean up its own temporary directory.
Pass scenario identifiers separately and keep the path checks enabled.
See the [Python security preflight run](https://github.com/TryUniCAD/Kit/actions/runs/47546745380/job/145757100994).
