# SOLIDWORKS property reader cleanup

The property name dictionary reader now reuses the case folded name for its
duplicate check and insertion. The property identifier reader's rationale now
describes its canonical decimal and signed range checks rather than claiming it
detects reserved name collisions. Public interfaces, accepted values, errors,
and decoded output are unchanged.

These changes do not add support for additional property owners, configuration
tables, or design tables. The presentation table walker consumes formatting
defaults and does not return table rows or configuration associations.

Ruff check and format check passed on the changed Python files. Pyright reported
zero errors and warnings, while noting three unrecognized repository settings.
Source review confirmed the table walker and its caller only consume defaults.
No tests or CAD application validation were run.
