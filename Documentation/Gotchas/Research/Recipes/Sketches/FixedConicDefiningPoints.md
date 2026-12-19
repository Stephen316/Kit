# Fixed conics hold their defining points

The standalone sketch checker assumed one native fixed relation per segment.
The catalogue builder fixes the non-origin defining points and anchors the apex or centre to the sketch origin.
The saved parabola has three fixed point relations.
The saved partial ellipse has four because its two trim endpoints and two axis points have distinct IDs even where their coordinates coincide.

Deduplicate conic points by sketch point ID when applying relations.
When verifying them, require the origin anchor and distinct fixed operands at every remaining defining position.
The complete offline checker accepted both saved parabola records and the saved partial ellipse record after this change.

[Sketch point IDs](https://help.solidworks.com/2026/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.ISketchPoint~GetID.html)
