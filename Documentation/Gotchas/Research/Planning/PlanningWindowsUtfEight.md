# Planning regeneration needs consistent UTF-8 reads on Windows

The planning builder writes UTF-8 output but uses the interpreter default encoding for several reads.
On this Windows Python 3.13 environment, immediate regeneration and checking reported stale files containing non-ASCII text.
The files were not equivalent under those default decoding settings.

Set `PYTHONUTF8=1` in the command environment before running both builder commands.
Regeneration followed by `--check` then passed for the owner-trace register update.
This process setting does not change global configuration.
Keep generated files tied to their sources instead of editing them manually.

See the [builder](../../../../re/automation/Planning/Build.py) and [owner-trace change](../../../Changes/Research/Loader/SerializerOwnerTracing.md).
