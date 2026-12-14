# Mounted probes have no checkout ancestors

## Expectation

A repository-relative fallback can appear harmless when the qualification container supplies its checkout root explicitly.

## Actual behavior

The probe mounts at `/probe.py`, which has no fourth parent directory.
Python evaluates an `os.environ.get` default expression even when the requested variable exists.
Computing the fallback in that expression therefore raised `IndexError` before writer generation.
The real pinned-container failure is retained in `D:/KitRuns/ReaderWriterProbeDebug20261207/stderr.txt`.

## Workaround

Read the explicit root first. Compute the repository-relative fallback only when the variable is absent.
Keep the container's explicit root binding and ordinary host regression path.
