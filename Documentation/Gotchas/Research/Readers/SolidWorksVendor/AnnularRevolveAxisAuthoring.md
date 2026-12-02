# P05 revolve axis authoring

The manual P05 recipe describes selecting the temporary world Z axis. The
recorded SOLIDWORKS capture creates a fixed construction line on the authored
meridian, selects the profile, and passes that profile to `FeatureRevolve2`.
The construction line lies on the world Z axis.

Use the capture and reopen evidence to identify the native axis. Each saved
file's receipt observes the construction line and selector type 10. It does
not report the revolve's selected persistent entity. Capture that entity and
its owner directly before treating either the temporary datum or the sketch
segment as a proved portable selection target.
[Capture implementation](../../../../../re/automation/CaptureTools/SolidWorksAuthoring/SolidWorksCapture.cs),
[P05 read evidence](../../../../../re/solidworks/records/AnnularSourceReadEvidence.md)
