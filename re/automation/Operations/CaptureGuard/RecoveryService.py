import hashlib
import json
import pathlib
import subprocess
import sys
import time

from CustodyClient import CustodyClient
from CustodyFiles import ProcessCreation, publish, read, safe_path
from RecoveryCanary import pinned


def service(config_path, gate_path, request=None):
    config = read(config_path)
    if config.get('armed') is not True:
        raise ValueError('recovery service is unarmed')
    stage = safe_path(config['stage'])
    source = safe_path(config['source_root'])
    pin = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    if pin != config['source_pin'] or pin == config['failed_source_pin']:
        raise ValueError('recovery requires an exact fresh fix bearing source')
    if subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=all'], text=True):
        raise ValueError('recovery source is not clean')
    from RecoveryEvidence import ReadPinned
    fix = ReadPinned(config['fix_evidence'])
    if fix['source_pin'] != pin or fix['status'] != 'native_recovery_verified':
        raise ValueError('fix evidence is unproven')
    sys.path[:0] = [str(source / 're/automation'), str(source / 'src')]
    from ParallelHost import ParallelHost
    from PromoteHost import PromoteHost
    from MemoryAdmission import BuildBudget, ProjectMemory
    from EncoderRoundTrip.DesktopCapacity import memory_status
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    budget = BuildBudget(config['memory_observations'])
    runtime = safe_path(config['runtime'])
    host = ParallelHost(config['policy'], runtime)
    if host.fallback is None or host.fallback['selected'] != host.policy['reduced']:
        raise ValueError('recovery must start at the recorded three worker fallback')
    if host.fallback['evidence']['lifetime_sha256'] != fix['failure_lifetime_sha256']:
        raise ValueError('fix does not bind the recorded failed lifetime')
    identities = set()
    for row in config['rosters']:
        cases = ReadPinned(row)
        if any(case['recipe'] != 'P02' for case in cases):
            raise ValueError('recovery roster contains a nonqualification case')
        for case in cases:
            identity = json.dumps(ValidateSolid(case), sort_keys=True)
            if identity in identities:
                raise ValueError('qualification cases repeat across recovery rungs')
            identities.add(identity)
    for plan_path in runtime.parent.glob('Run*/AuthoringPlan.json'):
        plan = json.loads(safe_path(plan_path).read_bytes())
        for sample in plan['samples'].values():
            case = sample.get('case', {})
            if case.get('recipe') == 'P02':
                normalized = ValidateSolid({key: value for key, value in case.items() if key != 'id'})
                if json.dumps(normalized, sort_keys=True) in identities:
                    raise ValueError('recovery would reuse a historical qualification case')
    client = CustodyClient(gate_path)
    if request is None:
        request = client.request(owner=config['owner'], after=config['after'], before=config['before'],
                                 lease_seconds=config['lease_seconds'], wait_seconds=config['wait_seconds'])
    outcome = dict(status='waiting', request=str(request), promotions=[])
    try:
        client.wait(request, 'Held', config['wait_seconds'] + 5)
        for cycle, (workers, rung) in enumerate(((5, 'parallel'), (7, 'expanded'))):
            client.check(request)
            if not ProjectMemory(memory_status()['available_physical_bytes'], workers, budget)['admitted']:
                outcome['status'] = 'memory admission retained current ceiling'
                break
            target = config['policy'][rung]
            selected = ReadPinned(target)
            if selected['desktop_workers'] != workers:
                raise ValueError('recovery ladder rung differs')
            folder = stage / ('Five' if workers == 5 else 'Seven')
            folder.mkdir(exist_ok=False)
            packet = dict(source_root=str(source), source_pin=pin, output=str(folder),
                          host=target, cases=config['rosters'][cycle], gate=str(gate_path), request=str(request))
            publish(folder / 'Packet.json', packet)
            with (folder / 'stdout.log').open('xb') as output, (folder / 'stderr.log').open('xb') as errors:
                arguments = [sys.executable, '-B', str(pathlib.Path(__file__).with_name('RecoveryCanary.py')), str(folder / 'Packet.json')]
                child = subprocess.Popen(arguments, stdin=subprocess.DEVNULL, stdout=output, stderr=errors,
                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                publish(request / ('Child' + str(cycle) + '.json'), dict(identity=client.identity, token=request.name,
                        pid=child.pid, created=ProcessCreation(child.pid), command=subprocess.list2cmdline(arguments)))
                end = time.monotonic() + 60
                while not (folder / 'Ready.json').exists():
                    client.check(request)
                    if child.poll() is not None or time.monotonic() >= end:
                        raise RuntimeError('canary preparation failed before native admission')
                    time.sleep(.05)
                boundary = dict(client.inspect(request), source_pin=pin, host=target)
                publish(folder / 'Boundary.json', boundary)
                client.begin(request, cycle)
                client.wait(request, 'Working' + str(cycle), 5)
                client.check(request)
                publish(folder / 'Run.json', dict(at=time.time()))
                result = child.wait()
            if result:
                raise RuntimeError('native canary failed; retain current ceiling and all evidence')
            client.check(request)
            client.rehold(request, cycle)
            measured = read(folder / 'Measured.json')
            receipt = dict(measured, schema_version=1, previous_sha256=hashlib.sha256(host.receipt.read_bytes()).hexdigest(),
                           host=target, workers=workers, source_root=str(source), source_pin=pin,
                           failed_source_pin=config['failed_source_pin'], fix_evidence=config['fix_evidence'],
                           failure_lifetime_sha256=fix['failure_lifetime_sha256'], boundary=pinned(folder / 'Boundary.json'),
                           memory_observations=config['memory_observations'])
            publish(folder / 'Recovery.json', receipt)
            transition = PromoteHost(host, pinned(folder / 'Recovery.json'), owner=config['owner'],
                    inspect_boundary=lambda: client.inspect(request),
                    free_memory=lambda: memory_status()['available_physical_bytes'],
                    publish_transition=lambda transition: client.commit(request, cycle + 1, transition))
            outcome['promotions'].append(transition)
        else:
            outcome['status'] = 'five and independently measured seven promoted'
    except Exception as error:
        outcome.update(status='failed or expired; capture handed back', error=str(error))
        raise
    finally:
        client.finish(request)
        publish(stage / 'ServiceResult.json', outcome)


if __name__ == '__main__':
    gate_path = pathlib.Path(sys.argv[2])
    request = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else None
    try:
        service(pathlib.Path(sys.argv[1]), gate_path, request)
    finally:
        if request is not None and not (request / 'Finish.json').exists():
            CustodyClient(gate_path).finish(request)
