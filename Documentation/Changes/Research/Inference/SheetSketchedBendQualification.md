# Sheet sketched-bend qualification

The SOLIDWORKS qualification catalogue accepts the written `sm-sketched-bend` case. It builds the pinned 40 ? 20 ? 1 mm sheet, fixes a line at x = 20 mm on the top face, selects the x < 20 mm side and requests a 90? centerline bend with 1 mm default radius. Reopened readings capture the typed bend settings and fixed-face selection, the line, sheet controls, and both bend cylinders. Independent checks use the 0.5 K-factor to calculate the centerline allowance, the formed body volume, centroid, bounds and bend cylinder positions.

This route is research capture infrastructure, not a production writer or an acceptance claim. Actual vendor creation, selection, editing and reopening have not been run; an unexpected bend direction or selection fails the checks.

Verification: the shared compiler process passed against installed interop without launching SOLIDWORKS. An offline synthetic receipt process accepted the predicted bend and rejected changes to its line, fixed side, radius and volume.
