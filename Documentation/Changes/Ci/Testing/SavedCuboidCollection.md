# Saved cuboid collection repair

The saved-cuboid API integration module uses `SavedCuboidReadTests.py` so it can collect alongside the existing saved-corpus codec module named `SavedReadTests.py`. All cases and assertions remain unchanged. The shared merge-queue planner and shards continue to execute both suites.

The rejected candidate `f7d9d0d59189f1e805847abbdccdec23f14c2729` stopped during collection with an import-file mismatch in [the planner log](https://github.com/TryUniCAD/Kit/actions/runs/46419290150/job/141849963224). Static inspection found no imports or command selections referencing the renamed API module. Complete collection and execution on the repaired merge candidate remain required; this rename establishes no CAD acceptance.

Local verification with locked Python 3.14 tooling collected all 96 cases from the two modules together in 4.31 seconds. The renamed module is byte-identical to its predecessor. The planning builder regenerated its views and `--check` confirmed freshness. These checks do not replace candidate execution.
