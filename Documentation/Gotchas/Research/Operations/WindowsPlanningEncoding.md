# Windows planning checks need UTF-8 reads

## Expectation

A planning build followed immediately by its `--check` command should pass without changed source files.

## Actual behavior

During the guard restoration on 2026-12-10, both commands used Windows CPython 3.14.6.
The build generated nineteen views. The immediate check reported eight stale views.
`Build.py` writes generated files with explicit UTF-8 encoding, but its check reads them with the process default encoding.
A Windows process using a different default encoding interprets the generated Unicode text differently.
The differing files included Markdown and SVG outputs with non-ASCII text.

## Workaround

Set `PYTHONUTF8=1` before both commands, or pass `-X utf8` to Python.
Use the same interpreter and encoding for generation and verification.
The restoration then regenerated nineteen views and passed the immediate check.
Do not edit generated views to compensate for the encoding mismatch.

See the [planning workflow](../../../Planning/AgentWorkflow.md#regenerate-and-publish) and [restoration entry](../../../Changes/Research/Workers/SolidWorks/Operations/CaptureGuardRestoration.md).
