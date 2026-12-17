# Generate planning views with UTF-8 on Windows

## Expectation

The unchanged planning generator should reproduce the same tracked bytes across supported hosts.

## Actual behavior

Some generator inputs use `Path.read_text()` without an explicit encoding.
Windows PowerShell can launch Python with the legacy Windows encoding.
UTF-8 punctuation then becomes incorrect text, and a later check can report stale views.

## Workaround

Set `PYTHONUTF8=1` for the generator process before building or checking the planning views.
Use the same environment for both commands.
Inspect the diff for unexpected punctuation changes before publication.

This occurred during `A08-OwnedAttachRecovery` on Python 3.14.6 under Windows PowerShell.
Rebuilding with UTF-8 restored the existing text, and the generator check passed.
The generator is unchanged by that task.
