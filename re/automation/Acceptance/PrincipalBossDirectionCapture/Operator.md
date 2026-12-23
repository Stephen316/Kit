# Capture instructions: principal-plane boss direction

You make 12 SOLIDWORKS parts on Windows and measure each one. Nothing here runs the rule or any reader. Do not open the parts with anything except SOLIDWORKS.

Frozen split SHA-256: 086dfb54534d557d85c2f5f0cc498b70a8ad3bf72c216c97721aff420fd953a7

## For each row

1. Start a new part from the default Part template (millimetres). Add nothing else: no notes, annotations, configurations or equations.
2. Select the sketch plane in the row and start a 2D sketch. Draw one closed polygon through the profile points in order with the Line tool, then close it back to the first point. In Edit Sketch, select each vertex and use the point PropertyManager X and Y fields to set its signed sketch-local coordinates in mm to both decimal places; do not place by eye. Remove unintended automatic relations if they prevent exact placement. Recheck all vertices, then exit the sketch (Sketch1).
3. Extruded Boss/Base on Sketch1: Blind, the depth in the row, Reverse Direction ticked only when the row says Yes. No Direction 2, no thin feature, no draft (Boss-Extrude1).
4. Save As the file name in the row. Record save_status.saved (true on success), save_status.errors and save_status.warnings (both 0 for a healthy save); then close the part. Make every row as a new part; never edit a saved part to make the other depth.
5. Reopen the saved file. Record open_status.errors and open_status.warnings (both must be 0). Check the plane, depth and reversal. In Edit Sketch, select each vertex again and read its signed X and Y from the point PropertyManager in profile order; exit without saving changes. Do not copy the planned points as readback.
6. Mass Properties (mm, at least 4 decimals): number of solid bodies, number of surface bodies, volume (mm3) and centre of mass X, Y, Z (mm).
7. In PowerShell: Get-FileHash -Algorithm SHA256 FILE. Write the lower-case hash.
8. Save only the object at record.template from Requests/<save>.json as record.file (<save>.json) next to the part. Do not include a "record" or "template" wrapper. Fill every null. Keep "synthetic": false. Put the values you read back from the reopened part under "parameters"; solidworks_revision is the version shown in Help > About SOLIDWORKS.

Return one folder holding exactly the 12 .SLDPRT files and their 12 .json records, nothing else. Do not rename files. The folder path must not contain the words holdout, hidden, canary, V8, P05 or revolve.

The sketch-local +X and +Y axes in world coordinates are Front (+X, +Y), Top (+X, -Z), and Right (-Z, +Y). See re/solidworks/records/Resolvedfeatures.md, sections 2 and 7. Use the sketch fields, not the screen or world axes, for point entry.

Do not give this operator table or the request JSON to a rule or scorer.

## The 12 saves

| # | File to save | Sketch plane | Reverse direction | Depth (mm) | Profile |
|---|---|---|---|---|---|
| 1 | D0e4329eb60Source.SLDPRT | Front Plane | Yes | 30.64 | A |
| 2 | D0e4329eb60EditedControl.SLDPRT | Front Plane | Yes | 18.05 | A |
| 3 | D46b6f02acfSource.SLDPRT | Right Plane | Yes | 34.85 | B |
| 4 | D46b6f02acfEditedControl.SLDPRT | Right Plane | Yes | 20.72 | B |
| 5 | D8b16399064Source.SLDPRT | Front Plane | No | 20.23 | C |
| 6 | D8b16399064EditedControl.SLDPRT | Front Plane | No | 8.76 | C |
| 7 | Dacbbb4621eSource.SLDPRT | Top Plane | Yes | 23.95 | D |
| 8 | Dacbbb4621eEditedControl.SLDPRT | Top Plane | Yes | 35.06 | D |
| 9 | Dde71b79f9aSource.SLDPRT | Right Plane | No | 14.17 | E |
| 10 | Dde71b79f9aEditedControl.SLDPRT | Right Plane | No | 25.67 | E |
| 11 | Dea446ba24fSource.SLDPRT | Top Plane | No | 21.03 | F |
| 12 | Dea446ba24fEditedControl.SLDPRT | Top Plane | No | 14.37 | F |

## Profiles (sketch X, Y in mm)

- Profile A (case 0e4329eb6042680a): (-25.83, -37.03), (-18.93, -28.52), (-19.25, -22.62), (-27.26, -20.18), (-34.11, -26.73)
- Profile B (case 46b6f02acfa9e591): (28.19, 32.40), (19.24, 30.71), (16.29, 18.09), (24.39, 12.75), (30.23, 17.28), (38.58, 22.54), (33.93, 29.28)
- Profile C (case 8b16399064039d09): (-20.25, -20.87), (-24.17, -23.96), (-29.11, -33.84), (-21.91, -36.44), (-12.10, -31.65), (-12.60, -24.52)
- Profile D (case acbbb4621e4c8da0): (29.18, 18.19), (28.42, 24.50), (20.89, 26.30), (12.85, 24.19), (15.10, 17.44), (18.29, 11.53), (27.92, 11.25)
- Profile E (case de71b79f9aec10e7): (-22.86, -30.43), (-16.16, -27.59), (-18.60, -20.47), (-25.86, -14.95), (-33.40, -15.94), (-30.80, -29.09)
- Profile F (case ea446ba24f337a65): (14.71, 20.82), (14.65, 15.56), (20.83, 8.63), (26.47, 11.64), (30.26, 17.46), (23.44, 26.91), (17.26, 25.99)

Each profile is used by the two saves of one case only; the two saves differ only in depth.
