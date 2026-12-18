# Working extrusion checkpoints and mate controls

Run RunSolidWorks.py with learning enabled to compare a retained extrusion
against its training checkpoint. Inspect `extrusion_candidates` for the
source, owner, document, native measurements in metres and any differences.
A mismatch holds the model before validation planning. Matches remain
training evidence only. Two-direction blind ends also expose both parameters
and byte spans on `solidworks.research_two_direction` in the feature timeline.

At 1e73d9831b a two-direction boss matched 10 and 5 mm. An offset boss
matched 4.1875 mm depth and 5 mm offset magnitude. The mixed run exited
3 with five holds including independent qualification and offset controls.

When assembly mates link to their component documents, learning prepares
parallel-face endpoint controls in MateControls.json. Resume checks both
role plans and their working source bindings before reuse. This calibration
cannot determine the original mate types or authorize capture. At 86e9dfaa60
the planner reused both plans on a three-mate assembly and refused a changed
validation plan. The coincident fixture is available separately.

Sketch block definition and instance builders and three guided pattern
builders passed offline compilation. Native solving and reopen remain open.
