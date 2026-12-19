# Guided pattern preselection

The existing curve-, sketch-, and table-driven SOLIDWORKS catalogue recipes
use their marked seed selection to initialize the native pattern definition.
The builders omit the redundant `PatternFeatureArray` setter that faulted in
batch `bfed443c193a5597`. The recipe inputs, pattern properties, and existing
measurement checks still apply.

The complete catalogue capture library compiled with the .NET Framework
64-bit C# compiler in C# 5 mode against the installed SOLIDWORKS interop
assemblies. Native authoring and reopen verification are pending on the
production owner's capture lane.

See [guided pattern seed selection](../../../../Gotchas/Research/Workers/GuidedPatternSeedSelection.md)
for the failing batch evidence.
