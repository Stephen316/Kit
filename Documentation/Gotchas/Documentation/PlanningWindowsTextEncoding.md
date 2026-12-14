# Planning checks require UTF-8 text mode on Windows

## Expectation

Running the planning generator and then `--check` should reproduce the same files.

## Observation

Python 3.14 on this Windows host used its legacy text encoding for calls without an explicit encoding.
The generator wrote UTF-8 output, but its check read that output through the legacy encoding.
Eight Markdown, diagram and HTML outputs with non-ASCII text were reported stale immediately after generation.
The ASCII JSON outputs matched.

## Workaround

Set `PYTHONUTF8=1` before both commands.
Regenerate the views and repeat the check.
The capture task used this setting and obtained `Planning views match all recorded sources`.
Keep the UTF-8 source and output bytes intact.
Do not edit generated files to reproduce the misdecoded characters.
