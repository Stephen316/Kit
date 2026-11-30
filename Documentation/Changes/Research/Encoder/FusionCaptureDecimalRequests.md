# Preserve decimal capture requests

Saved-cuboid holdout preparation validates dimensions as decimal values and stores their decimal text in `Request.json`.
For example, `1.0000000000000001` remains distinct from `1.0` through preparation and Fusion parameter-expression authoring.
Geometry coordinates and measurement comparisons still use floats, as required by the native geometry API.
Nonpositive, nonfinite, overflowing and float-underflowing requests refuse before creating the output directory.

Use the existing `Prepare.py holdout OUTPUT --holdout NAME,WIDTH,DEPTH,HEIGHT,EDITED_HEIGHT` command twice with distinct names.
Existing numeric anchor and auxiliary requests remain supported.

Verification: real preparation processes retained distinct decimal height strings in their published request.
Invalid equal-height and nonfinite requests refused without creating output directories.
No new native capture or CAD acceptance is claimed; remote PR validation and queue acceptance remain separate.
