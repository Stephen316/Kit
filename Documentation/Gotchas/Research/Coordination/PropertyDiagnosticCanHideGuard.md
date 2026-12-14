# A property diagnostic can hide its guard

A strict SOLIDWORKS decode can return a document with `solidworks.part_text_properties_unavailable`. The property wrapper catches several SDK exceptions and emits the same diagnostic code. A top-level exception traceback therefore misses the guard, and the diagnostic code alone cannot distinguish root or class rejection from an empty native owner.

Replay the same verified discovery archive with the scoped property trace and compare the neutral hash against an untraced strict open. Preserve the observed guard and class as evidence of SDK behavior. See [first property guard diagnostics](../../../Changes/Research/Investigator/FirstGuardDiagnostics.md).
