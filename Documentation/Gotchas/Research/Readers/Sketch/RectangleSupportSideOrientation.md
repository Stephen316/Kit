# Rectangle sides can change local orientation with support

In retained P01 controls, the same native width and height do not always align
with the same local coordinate axes after changing the support plane. Treating a
particular named dimension as a fixed local x or y component can swap the model.

Compare the typed edge graph, support frame and dimension lengths without assuming
a fixed edge order. The observed plane variants establish only their measured
frames and orientations; they do not qualify arbitrary placements or rotations.
