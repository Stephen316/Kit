# Face calibration reader separation

The face calibration owner verifies the frozen baseline with its own recorded reader and independently pins the plan's nonredirected working reader, revision and corpus manifest for P04 face decoding. The two checkouts need not be the same. The owner still verifies the frozen baseline, its supervisor and live guard snapshot, and calls `CheckExposure(plan, exposed)` before using the registry tokens. The separately delivered schema-2 face challenge supplies that exposure check.

An offline check verified the real frozen baseline reader and all 51,155 exposure tokens against a schema-2 plan, rejected a changed token set, and decoded the retained P04 historical occurrence with the independently pinned working reader. The current P04 progress guard held the cut-extrude scope, so no capture was attempted. This does not establish a hole face occurrence.
