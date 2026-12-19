# Planar origin selection fails in the 3D sketch finalizer

The retired `loft-centerline` capture at
`Registry/g2/Captures/loft-centerline/Retired/1797722172239888100` failed while
selecting `Point1@Origin` as `EXTSKETCHPOINT`. The solver reported two
under-constrained points on the active 3D sketch. The finalizer now uses the
active sketch's relation manager to fix under-constrained 3D entities and skips
entities already constrained by an earlier fix. Use the resulting sketch
status and the retained centerline coordinates to verify the change in native
capture.

[AddRelation API](https://help.solidworks.com/2026/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchRelationManager~AddRelation.html)
