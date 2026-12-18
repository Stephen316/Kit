# Sheet jog qualification

The SOLIDWORKS qualification catalogue accepts the written `sm-jog` case. It builds the pinned 40 ? 20 ? 1 mm sheet, fixes a line at x = 20 mm on the top face, selects the x < 20 mm side and requests a 90? jog with 5 mm offset and 1 mm radius. Reopened readings capture the typed settings, fixed-face selection, source line, sheet controls and bend cylinders. Independent checks use a two-quarter-bend centerline model to predict the formed volume, centroid, bounds and cylinder axes.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual vendor creation and reopening have not been run; native placement, direction or dimension conventions that differ from the predicted model fail qualification.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. An offline synthetic receipt process accepted the predicted jog and rejected changes to its line, fixed side, radius, offset and volume.
