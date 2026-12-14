# Pytest collection requires distinct module basenames

Expected: test modules in separate semantic directories can share the same filename.

Observed: the repository collection preflight imports modules by basename. A new `Continuous/ProgrammeTests.py` collided with the existing `Defaults/ProgrammeTests.py`, preventing complete-suite collection. The [failed collection job](https://github.com/TryUniCAD/Kit/actions/runs/47719725798/job/146304315405) records the import mismatch.

Workaround: use the distinct `ContinuousBatchTests.py` name and retain the existing complete-suite collection path. Separate directories alone do not prevent this import collision.
