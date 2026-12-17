import hashlib
import json
import pathlib
import sys
import time

import PromoteHost as transition_module
from ParallelHost import ParallelHost
from RecoveryEvidence import CheckBoundary, CheckRecovery

directory = pathlib.Path(sys.argv[1]).absolute()
directory.mkdir()
policy = {}
for name, workers in (('serial', 1), ('reduced', 3), ('parallel', 5), ('expanded', 7)):
    path = directory / (name + '.json')
    path.write_text(json.dumps(dict(desktop_workers=workers, desktop_group_size=1,
                                    desktop_schedule='staggered', desktop_oracle_wait_seconds=1800,
                                    verification_mode='fresh_process')))
    policy[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
fallback = directory / 'ParallelHostFallback.json'
original = json.dumps(dict(schema_version=3, selected=policy['reduced'], evidence=dict(lifetime_sha256='failure'), history=[])).encode()
fallback.write_bytes(original)
owner = dict(pid=12345, created='test-launcher')


def boundary():
    return dict(owner=owner, mutex='Local\\KitResearchControllerOracle', mutex_held=True,
                open_attempts=0, native_processes=[], launcher_held=True, at=time.time())


for update in (dict(mutex_held=False), dict(open_attempts=1), dict(native_processes=[42]),
               dict(launcher_held=False), dict(owner={}), dict(at=time.time()-6), dict(at=float('nan'))):
    try:
        CheckBoundary(dict(boundary(), **update), owner, time.time())
    except ValueError:
        pass
    else:
        raise AssertionError('unsafe boundary admitted: ' + str(update))
record_path = directory / 'Recovery.json'
record_path.write_text('{}')
record = dict(path=str(record_path), sha256=hashlib.sha256(record_path.read_bytes()).hexdigest())
host = ParallelHost(policy, directory)
try:
    transition_module.PromoteHost(host, record, owner=owner, inspect_boundary=boundary,
                                  free_memory=lambda: 30*1024**3)
except (KeyError, ValueError):
    pass
else:
    raise AssertionError('empty recovery evidence admitted')
assert fallback.read_bytes() == original
assert not (directory / 'ParallelHostTransitions').exists()
record_path.write_text('{"tampered":true}')
try:
    CheckRecovery(record, 'old', policy['parallel'], owner, boundary(), 30*1024**3)
except ValueError:
    pass
else:
    raise AssertionError('changed evidence admitted')

real_validation = transition_module.CheckRecovery
calls = []


def simulated_validation(record, previous, target, observed_owner, observed_boundary, free):
    calls.append(target)
    CheckBoundary(observed_boundary, observed_owner, time.time())
    assert previous == hashlib.sha256(fallback.read_bytes()).hexdigest()
    return dict(ended=time.time()-1, failure_lifetime_sha256='failure')


transition_module.CheckRecovery = simulated_validation
try:
    for rung in ('parallel', 'expanded'):
        before = fallback.read_bytes()
        result = transition_module.PromoteHost(host, record, owner=owner, inspect_boundary=boundary,
                                               free_memory=lambda: 30*1024**3)
        assert result['selected'] == policy[rung]
        assert len(calls) == (2 if rung == 'parallel' else 4)
        assert (directory/'ParallelHostTransitions'/(hashlib.sha256(before).hexdigest()+'.json')).read_bytes() == before
        assert host.fallback['history'][0] == json.loads(before)
        host = ParallelHost(policy, directory)
        assert host.select(free_memory_bytes=30*1024**3, budget=dict(
            schema_version=1, reserve_bytes=6*1024**3, per_worker_bytes=1024**3,
            sealed_wait_seconds=600, safety_numerator=5, safety_denominator=4,
            observations=[dict(group_peak_bytes=4*1024**3, concurrent_workers=5)]))[1] == policy[rung]
    try:
        transition_module.PromoteHost(host, record, owner=owner, inspect_boundary=boundary,
                                      free_memory=lambda: 30*1024**3)
    except ValueError:
        pass
    else:
        raise AssertionError('promotion beyond seven admitted')
finally:
    transition_module.CheckRecovery = real_validation
assert (directory/'ParallelHostTransitions'/(hashlib.sha256(original).hexdigest()+'.json')).read_bytes() == original
current = fallback.read_bytes()
fallback.write_bytes(current + b' ')
try:
    ParallelHost(policy, directory)
except (ValueError, FileNotFoundError):
    pass
else:
    raise AssertionError('changed transition pointer admitted')
fallback.write_bytes(current)
run = directory/'Old'
capture = run/'NativeAttempts/attempt/Capture'
worker = capture/'worker'
worker.mkdir(parents=True)
(capture/'DesktopSchedule.json').write_text(json.dumps(dict(status='failed', ended=1)))
(worker/'Lifetime.json').write_text(json.dumps(dict(failure='startup rejected', attached=None, retry_kind='native_exit', unexpected_native_exit=True, exit_observed=True)))
entry = dict(name='Old', run=str(run), generated_host=policy['expanded'])
host.observe([entry])
assert host.fallback['selected'] == policy['expanded']
(capture/'DesktopSchedule.json').write_text(json.dumps(dict(status='failed', ended=time.time())))
host.observe([entry])
assert host.fallback['selected'] == policy['parallel']
assert host.fallback['history'][0]['kind'] == 'measured_recovery'
assert host.fallback['observation_floor'] > 1
print('passed real filesystem boundary denial tamper refusal simulated one-rung journal restart and renewed fallback; native acceptance not exercised')
