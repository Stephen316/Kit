# SOLIDWORKS partial annular source authoring

A separate native source-authoring recipe recreated the sealed 135°
annular case in SOLIDWORKS 34.4.1.1011. The recipe used AddToDB while
creating the rectangle, restored the option, and applied the normal
driving relations and dimensions. The sketch was fully defined and
measured 52.25 mm². The single solid measured 554.0002295064751 mm³
with centroid (1.5185890949995633, 3.6661983888198306, 4.75) mm.
The three sketch dimensions and the forward 135° revolve angle had
the expected independent native owners.

The owned process saved the source part with no errors or warnings
and exited normally. Both independent stock checks passed. The first
phase establishes native source authoring for this exact input.
Any fresh open, edits and final-restore results require their own
separately sealed witness.

[Source archive, first-stage measurements and control pins](../../../../../../re/solidworks/measurements/2026/AnnularPartialSourceAuthoring.json) ·
[Earlier AddToDB cleanup failure](SolidWorksAnnularAddToDbNativeObservation.md)
