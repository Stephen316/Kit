# Face-supported sketch qualification

The SOLIDWORKS qualification catalogue accepts the written `sketch-on-face` case. It builds the pinned 40 ? 20 ? 10 mm block and places a fixed 6 mm diameter circle on its top face at (20, 10, 10) mm. Reopened readings include the circle, typed support face, source ownership, sketch transform, feature history and seed-body measurements. Independent checks require the original top plane and unchanged block, the specified circle, and a transform consistent with that plane.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual vendor creation and reopening remain unverified; mismatched support or geometry fails qualification.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. Offline synthetic receipt checks accepted the expected case and rejected altered source ownership, circle, transform and volume; a changed compiled seed pin was also refused.
