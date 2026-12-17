# Sparse native captures require the complete source manifest

## Expectation

Materializing `re/automation` and the SDK appears sufficient to start native catalogue work.

## Observation

The native source manifest also requires the tracked stock control under `re/solidworks/examples/.SLDPRT/`.
The controller can start its listener before the first capture worker checks that manifest.
An omitted control therefore leaves an attached application but rejects every worker before native case dispatch.
Python imports also require the tracked support modules under `re/Fusion/Study/`.

## Workaround

Materialize every path returned by `SolidSourceSet` at the selected revision.
Verify `ReadSolidPins` before native admission.
Keep `pyproject.toml` and `uv.lock` from that same revision.
Restore tracked bytes through Git and retain the original failed run.
Do not weaken the manifest check or copy a control from another source.
