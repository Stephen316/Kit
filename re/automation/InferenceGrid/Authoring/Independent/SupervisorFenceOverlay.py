# SPDX-License-Identifier: MIT
"""Run the original catalogue with an owner-bound fenced supervisor overlay."""
import argparse
import functools
import importlib.util
import os
import runpy
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTROL = HERE.parents[4]
sys.path[:0] = [str(CONTROL/'re/automation'),str(HERE.parent)]
from HeldSupervisorHook import Eligible
from ProgressCapture import Read


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--guard',required=True,type=Path)
    parser.add_argument('--cohort',required=True)
    args = parser.parse_args()
    guard = args.guard.resolve(strict=True)
    deployment = Read(guard/'CombinedDeployment.json')
    binding = deployment.get('held_recovery_overlay')
    if not isinstance(binding,dict) or Path(binding['controller_root']).resolve(strict=True) != CONTROL:
        raise ValueError('owner deployment does not bind this controller checkout')
    deadline = time.monotonic()+15
    while True:
        state = Read(guard/'Status.json')
        rows = [e for e in state['cohorts'] if e['name']==args.cohort]
        if (len(rows)==1 and rows[0].get('started') and rows[0].get('launches')
                and rows[0]['launches'][-1].get('pid')==os.getpid()):
            break
        if time.monotonic()>=deadline:
            raise ValueError('owner did not record this overlay dispatch')
        time.sleep(0.1)
    if state.get('status')!='running' or state.get('pid')!=os.getppid():
        raise ValueError('overlay must be a child of the active owner guard')
    entry, = rows
    if Eligible(entry,state,deployment,guard,dispatch_pid=os.getpid()) is None:
        raise ValueError('owner admission no longer applies')
    native = Path(entry['source_root']).resolve(strict=True)
    run = Path(entry['run']).resolve(strict=True)
    bases = (Path(sys.base_prefix).resolve(),Path(sys.prefix).resolve())
    sys.path = [str(native/'re/automation'),str(native/'src'),
                *[p for p in sys.path if p and any(Path(p).resolve().is_relative_to(b) for b in bases)]]
    for key, loaded in list(sys.modules.items()):
        location = getattr(loaded,'__file__',None)
        if (key.startswith('InferenceGrid') or (location and
                Path(location).resolve().is_relative_to(CONTROL))):
            del sys.modules[key]
    from InferenceGrid import CatalogueBatch
    spec = importlib.util.spec_from_file_location('FencedCatalogueBatch',CONTROL/'re/automation/InferenceGrid/CatalogueBatch.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    CatalogueBatch.RunSupervisor = functools.partial(module.RunSupervisor,SupervisorRoot=CONTROL)
    script = native/'re/automation/InferenceGrid/RunFeatureCatalogue.py'
    sys.argv = [str(script),'--directory',str(run),'--batch-format','solidworks',
                '--resume','--native-ready','--max-seconds','86400']
    runpy.run_path(str(script),run_name='__main__')


if __name__ == '__main__':
    main()
