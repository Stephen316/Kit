import hashlib
import json
import pathlib
import shutil
import sys
import uuid

from CustodyFiles import publish, safe_path
from PatchCustodyGuard import PatchCustodyGuard
from RecoveryCanary import pinned


def stage(output, runtime):
    output = safe_path(output)
    runtime = safe_path(runtime)
    output.mkdir(exist_ok=False)
    deployment = json.loads((runtime / 'CombinedDeployment.json').read_bytes())
    source = pathlib.Path(__file__).parent
    files = ['CustodyFiles.py', 'CustodyBoundary.py', 'CustodyGuard.py', 'CustodyClient.py',
             'CustodyLauncher.py', 'RecoveryHook.py', 'RecoveryService.py', 'RecoveryCanary.py',
             'RecoveryEvidence.py', 'PromoteHost.py', 'MemoryAdmission.py', 'ParallelHost.py']
    for name in files:
        shutil.copyfile(source / name, output / name)
    original = (runtime / 'GuardCombined.py').read_bytes()
    original_pin = hashlib.sha256(original).hexdigest()
    with (output / 'GuardCombined.py').open('xb') as destination:
        destination.write(PatchCustodyGuard(original, original_pin))
    seed = int(uuid.uuid4().hex[:8], 16)
    rosters = []
    for rung, workers in enumerate((5, 7)):
        path = output / ('FiveCases.json' if workers == 5 else 'SevenCases.json')
        cases = [dict(recipe='P02', parameters=dict(diameter_mm=10 + (seed + rung * 100 + index) / 100000000),
                      options=dict(basis='XY', direction=1, termination='blind')) for index in range(min(12, workers * 2))]
        publish(path, cases)
        rosters.append(pinned(path))
    config = dict(schema_version=1, armed=False, owner='A08-CustodyHandshake', stage=str(output),
                  runtime=str(runtime), after='Run12', before='Run13', lease_seconds=3600, wait_seconds=3600,
                  source_root=None, source_pin=None, failed_source_pin=deployment['source_pin'], fix_evidence=None,
                  memory_observations=deployment['memory_admission']['observations'],
                  policy=deployment['generated_host_policy'], rosters=rosters)
    publish(output / 'RecoveryService.json', config)
    publish(output / 'Preparation.json', dict(schema_version=1, armed=False, original_guard_sha256=original_pin,
            files={name: pinned(output / name)['sha256'] for name in files + ['GuardCombined.py', 'RecoveryService.json']},
            limitations=['first deployment requires authorized natural terminal boundary',
                         'fix bearing source and complete native recovery evidence remain unproven']))
    print(json.dumps(dict(stage=str(output), armed=False, original_guard_sha256=original_pin)))


if __name__ == '__main__':
    stage(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
