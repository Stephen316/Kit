# Working extrusion plan replay

When RunSolidWorks.py learns extrusion dimensions that agree with the
working file's native training checkpoint, it can replay the frozen pair
of qualification plans while the capture owner is stopped. This runs
the pinned guard and capture planners offline. It requires disjoint,
reserved inputs and no live controller attempts. Inspect the corresponding
entry in `Challenges.json` under `extrusions.intents`. A compatible proof
does not authorize native execution. A failed comparison stops repeat
attempts for unchanged replay inputs.

RunExtrusionPairs.py reproduced the two thin-boss plans from the
cf28b4aafb replay on guard 3d6f8f40a9 and capture 8f0791af90. The second
pass reused the cached proof. Both runs retained the native scope and
allowance holds with no dispatch.

At 031edfaaf6 the strict fillet command retained R3.75 as displayed
text while binding D1 and the feature radius to the exact 3.7536 mm
stored value. SDK JSON round-trip and learned radius owner replay
agreed on the live value and offset 16602. Edge identity remains open.
At e29ee62f3a MatePlacements.json retained six component matrices from
the three-mate control. These describe occurrence placements only.

At d9e70c3a45 three symmetric boss controls decoded to 10 mm total
and 5 mm on each side. At 88cf78ef75 the assembly placement audit
matched two declared mate classes and retained one unresolved reference.
Neither measurement establishes independent qualification or mate topology.
