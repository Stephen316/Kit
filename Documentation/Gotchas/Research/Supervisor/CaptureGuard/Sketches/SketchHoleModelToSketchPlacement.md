# Sketch-hole model-to-sketch placement

The support frame for a hole on a positive-Z cap stores translation `(0,0,-0.01)` m with an omitted basis. Applying that translation directly to the local circle center places a 10 mm cap below the model origin. The transform belongs to the world-to-sketch mapping. The profile stores a second copy, and its auxiliary transform can differ in other profile families.

Compare both source poses, check the selected branch, and invert the rigid pose before publishing a world center. Use the checked forward termination direction with the outward support normal to calculate the inward bore axis. The retained native cases confirm the sign by locating the removed-material centroid inside the original seed.

[World placement loader evidence and native replay](../../../../../Changes/Research/Workers/SolidWorks/Operations/SketchHoleWorldPlacement.md).
