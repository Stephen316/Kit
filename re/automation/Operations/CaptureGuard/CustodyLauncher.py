import pathlib
import runpy
import sys

from CustodyBoundary import BoundaryMutex
from CustodyFiles import safe_path
import CustodyBoundary

HANDOFF_MS = 120000


def launch(folder):
    folder = safe_path(folder)
    mutex = BoundaryMutex('Local\\KitResearchGuardLauncher')
    try:
        if not mutex.acquire(HANDOFF_MS):
            raise RuntimeError('another guard launcher retains custody')
        CustodyBoundary.launcher = mutex
        sys.path.insert(0, str(folder))
        with (folder / 'GuardCombined.stdout.log').open('a', buffering=1) as output, (folder / 'GuardCombined.stderr.log').open('a', buffering=1) as errors:
            sys.stdout, sys.stderr = output, errors
            runpy.run_path(str(folder / 'GuardCombined.py'), run_name='__main__')
    finally:
        CustodyBoundary.launcher = None
        mutex.close()


if __name__ == '__main__':
    launch(pathlib.Path(sys.argv[1]))
