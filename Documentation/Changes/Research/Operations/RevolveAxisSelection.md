# Select the typed revolution axis explicitly

**Historical proposal:** the later [revolve-cut investigation](../../../../re/solidworks/records/RevolveCutAuthoring.md) refuted this selection as a cut repair and recorded boss regressions. The consolidated candidate uses profile-only selection; the independent host fallback remains.

The SOLIDWORKS research catalogue now selects the profile's construction axis before it calls `FeatureRevolve2`.
The selection uses mark 4, as required by the vendor API.
The existing profile selection uses mark 0.

The change applies to cut, thin, midplane, and two-direction revolution builders.
It preserves their parameter domains and feature arguments.
No production converter calls a CAD runtime through this change.

The compilation cases now include four incident cut heights and both supported height endpoints.
The process and registered-interop checks verify compilation without starting SOLIDWORKS.
The focused local run passed all 202 checks on Windows with Python 3.14.
Native repair acceptance remains pending. Compilation does not prove that the incident is repaired.

See the [source analysis and acceptance procedure](../../../../re/solidworks/authoring/RevolveAxisSelection.md) and [axis selection gotcha](../../../Gotchas/Research/Supervisor/Runtime/RevolveAxisSelection.md).
