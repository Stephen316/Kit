# Sketch controls with no solid bodies

The usual solid control observer rejects zero bodies. P01 and P02 record a
single fully defined profile and no solid. Their timeline checks require
clean native reopen, an active profile, driving dimensions, a single region
and matching section geometry. The P01 plane variant uses world YZ coordinates.
Its width and height cannot be inferred by assuming an XY rectangle.

Keep these checks specific to the two sketch controls. The original solid
observer remains the default. See [training results](../../../../../Changes/Research/Workers/SolidWorks/Extrusions/TimelineClassLearning.md).
