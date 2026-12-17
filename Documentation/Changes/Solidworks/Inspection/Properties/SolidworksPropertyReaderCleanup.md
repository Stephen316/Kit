# SOLIDWORKS property reader cleanup

The property dictionary and section readers reuse each case folded name for
their duplicate check and insertion. Named section value admission now lives
in its own helper; it still performs the same checks and records the same
names and identifiers in the same order. Local
names in the summary, literal and XML readers distinguish authored fields,
save provenance, variants and encoding matches without changing their checks.
The display reader binds its already validated XML child once; its unit and
precision rules are unchanged. Table and tolerance presentation rationale now
describes the bounded walk, and the property identifier rationale no longer
claims to detect reserved name collisions. Public interfaces, accepted values,
errors, cursor reads and decoded output are unchanged.

These changes do not add support for additional property owners, configuration
tables, or design tables. The [table presentation gotcha](../../../../Gotchas/Conversion/Solidworks/SolidworksTablePresentationDefaults.md)
explains why consuming formatting defaults does not establish table row or
configuration association support. Drawing content is still rejected.

Verification is limited to static source review, Ruff, Black and Pyright on the
changed Python files. Pyright reported no errors or warnings and noted three
unrecognized repository settings. No tests or CAD application validation were
run.
