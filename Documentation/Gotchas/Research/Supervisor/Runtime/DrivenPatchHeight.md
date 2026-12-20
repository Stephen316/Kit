# A square can have a driven height

In batch `698c0012e28597d4`, `surface-filled` returned the requested 20 mm height with driven state 1 after the width dimension was added. The numerical match hid a dependent dimension. The trace did not record an equal-length relation, so its cause remains unknown.

Use explicitly constrained edges and check both driving states again after dimensioning. Verify the solved model coordinates before fill. Check reopened geometry and vary one dimension at a time before claiming independent editing.

In batch `7240ec43a4777a50`, selecting the mixed circle and line sketch also succeeded while section measurement failed. Selection success alone cannot establish a valid section. Inspect the region count and native result status before drawing conclusions about crossings.
