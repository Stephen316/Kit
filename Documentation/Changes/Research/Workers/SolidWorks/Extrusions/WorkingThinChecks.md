# Working thin boss depth and thickness

For a supported thin boss, RunSolidWorks.py binds the timeline length
to D1 after checking the native owner, dimension identities and byte
spans. Inspect `solidworks.research_thin_extent` for the previous generic
length, both wall values and signed extents. Secondary wall activity and
independent editing remain unqualified. The working reader names the
operation Extrusion while the native measurement calls it ExtruThin.

At 74dbaf928a all four strict real controls returned 10 mm axial depth.
Three had reported 2 mm in the generic length attribute. After correcting
the native type comparison at de321a91f0, replay against the four retained
training checkpoints matched the three lengths. Substituting the first
wall value for depth held the model in every case. This comparison does
not independently qualify the learned rule.

At f776ed120f the linked three-mate assembly selected coincident control
plans and reused them on resume. A changed validation plan was refused.
Concentric and perpendicular fixtures and helix, spiral and XYZ curve
builders passed offline compilation. No new native solver or reopen
measurements were made.
