# SOLIDWORKS annular AddToDB native observation

The same sealed 135° annular authoring input preserved the intended
rectangle corners when AddToDB was enabled for rectangle creation
on SOLIDWORKS 34.4.1.1011. The setting read false before creation,
true during creation, and false after restoration. The inner edge
measured world X = 1.75 mm at both heights and the outer edge measured
X = 7.25 mm. The prior collector without the override observed inner
X = 0. Both observations were made before explicit constraints.

The process ended with COM RPC error 0x800706BA during cleanup.
Its owned exit was observed with no forced termination. The native
normal-exit request and the deliberately intended stop were never
confirmed. The independent stock controls before and after each
opened and rebuilt normally. The trial produced no archive,
dimensioned sketch or qualified operational lifecycle.

[Setting, corner, and separate process receipt pins](../../../../../../re/solidworks/measurements/2026/AnnularAddToDbRectangleNativeObservation.json)
