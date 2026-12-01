# Synthetic transport markers and security analysis

The transport fixture was expected to test private-event filtering without
using real credentials. CodeQL classified its variable named Secret as
sensitive data printed to stdout/stderr and flagged the CLI-derived output
path despite its basename conversion.

Use an explicitly non-sensitive PayloadMarker for synthetic event bytes.
Select the output from the fixed supported report destinations; do not
construct paths from CLI input. Keep assertions that the marker never
appears in the parent process output or retained diagnostics, and retain
security scanning on the queue candidate.

[Failed native analysis](https://github.com/TryUniCAD/Kit/actions/runs/46420758093/job/141855874037)
