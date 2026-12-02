# Verification driver arguments remain filesystem inputs

Fresh-process test drivers accepted arbitrary source and destination arguments before reading files and invoking the saved-part codec. Python path-injection analysis follows these inputs into both the driver and public filesystem operations, even when the ordinary test passes trusted fixture paths.

Canonicalize and bound paths at the driver boundary before filesystem operations. Retain the argument interfaces, exact source and output digests, unsupported-input refusals and public SDK process checks. Keep path-injection analysis enabled. See the [candidate compatibility repair](../../../Changes/Ci/Testing/SavedPartCandidateCompatibility.md).
