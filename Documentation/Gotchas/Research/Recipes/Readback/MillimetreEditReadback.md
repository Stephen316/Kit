# Millimetre edits can round during native readback

Compare the compiled edit with the command in `observations.edits[].value`
exactly. Compare the edited and reopened parameter bindings separately
using the recipe's geometric checks. The command records what was sent.
The binding records a measured value converted back to millimetres.

In batch `194b49bd6f6e68fa` at `caf4011e`, the slot width in
`Caseb15a540da490281f` and face chamfer distance in `Casefed1b807fcb93b2d`
both preserved the exact commands. Each measurement was one binary64 step
above the command, including after a fresh reopen. Both restores matched
their baselines exactly.

| Command in mm | Edited and reopened binding in mm |
| --- | --- |
| 14.08701 | 14.087010000000001 |
| 2.81736 | 2.8173600000000003 |

Reproduce these two measurements with `(value * 0.001) * 1000` in binary64.
The first multiplication follows the metre conversion in `ProgramEdit.cs`.
Dividing by 1000 instead rounds differently for these inputs. The chamfer
receipt exposes the native radius in metres. The slot binding exposes
the converted width, so its intermediate value is inferred.

This calculation cannot explain a discrepancy in the command itself.
Keep the zero-tolerance command check in `CheckProgramReads.py`. The
earlier move-body and scale-body command failures still require new captures.

Across all eight verified slot and chamfer cases, the same conversion
reproduced every edited, reopened and restored binding. Five edited values
and one restore differed from their respective inputs by one binary64 step.
Offline replay of the full observations rejected both adjacent command
values for each case, with all bindings left unchanged.
