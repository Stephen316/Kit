# SPDX-License-Identifier: MIT
import hashlib
import json
import pathlib
import sys

from MemoryAdmission import BuildBudget, GenerationMemory, HasCapturePause, LaunchMemory
from ParallelHost import ParallelHost

directory = pathlib.Path(sys.argv[1]).resolve()
directory.mkdir()
policy = {}
for name, workers in (('serial', 1), ('reduced', 3), ('parallel', 5), ('expanded', 7)):
    path = directory / (name + '.json')
    path.write_text(json.dumps(dict(desktop_workers=workers, desktop_group_size=1,
                                    desktop_schedule='staggered', desktop_oracle_wait_seconds=1800,
                                    verification_mode='fresh_process')))
    policy[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
evidence = directory / 'MeasuredGroup.json'
evidence.write_text(json.dumps(dict(tracked_working_set_bytes_peak=4*1024**3,
                                    max_native_attached=5, monitor_error=None)))
budget = BuildBudget([dict(path=str(evidence), sha256=hashlib.sha256(evidence.read_bytes()).hexdigest())])
assert budget['per_worker_bytes'] == 1024**3
host = ParallelHost(policy, directory)
for free, expected in ((13*1024**3, 'expanded'), (13*1024**3-1, 'parallel'),
                       (11*1024**3-1, 'reduced'), (9*1024**3-1, None)):
    selected = host.select(free_memory_bytes=free, budget=budget)[1]
    assert selected == (None if expected is None else policy[expected])
assert host.fallback is None
state = {}
assert not GenerationMemory(state, host.last_admission, 1000)
state = json.loads(json.dumps(state))
assert not GenerationMemory(state, host.last_admission, 1600)
assert state['memory_incident']['cohort'] == 'unsealed_successor'
host.select(free_memory_bytes=13*1024**3, budget=budget)
assert GenerationMemory(state, host.last_admission, 1700)
assert 'memory_generation_wait' not in state and 'memory_incident' not in state
try:
    host.select()
except ValueError:
    pass
else:
    raise AssertionError('seven worker selection omitted its live memory check')
entries = []
for index, (rung, following) in enumerate((('expanded', 'parallel'), ('parallel', 'reduced'), ('reduced', 'serial'))):
    run = directory / ('Run' + str(index))
    capture = run / 'NativeAttempts/attempt/Capture'
    worker = capture / 'worker'
    worker.mkdir(parents=True)
    (capture / 'DesktopSchedule.json').write_text(json.dumps(dict(status='failed')))
    lifetime = worker / 'Lifetime.json'
    lifetime.write_text(json.dumps(dict(failure='feature rejected after attachment', attached=True)))
    entries.append(dict(name=run.name, run=str(run), generated_host=policy[rung]))
    host.observe(entries)
    assert host.select(free_memory_bytes=30*1024**3, budget=budget)[1] == policy[rung]
    lifetime.write_text(json.dumps(dict(failure='startup rejected', attached=None,
                                         retry_kind='native_exit', unexpected_native_exit=True, exit_observed=True)))
    host.observe(entries)
    assert host.select(free_memory_bytes=30*1024**3, budget=budget)[1] == policy[following]
    host = ParallelHost(policy, directory)
    host.observe(entries)
    assert host.select(free_memory_bytes=30*1024**3, budget=budget)[1] == policy[following]
assert host.fallback['incident_needs_repair']
assert len(list(directory.glob('ParallelHostFallback.*Z.json'))) == 2
run = directory / 'Sealed'
run.mkdir()
host_path = run / 'SolidWorksHost.json'
host_path.write_bytes(pathlib.Path(policy['expanded']['path']).read_bytes())
entry = dict(name='Sealed', run=str(run), memory_admission={},
             hashes={'SolidWorksHost.json': hashlib.sha256(host_path.read_bytes()).hexdigest()})
state = {}
assert not LaunchMemory(entry, state, 12*1024**3, budget, 1000)
assert not LaunchMemory(entry, state, 12*1024**3, budget, 1599)
assert 'memory_incident' not in state
state = json.loads(json.dumps(state))
assert not LaunchMemory(entry, state, 12*1024**3, budget, 1600)
assert state['memory_incident']['elapsed_seconds'] == 600
assert LaunchMemory(entry, state, 13*1024**3, budget, 1700)
assert 'memory_incident' not in state
assert hashlib.sha256(host_path.read_bytes()).hexdigest() == entry['hashes']['SolidWorksHost.json']
pause = run / 'CataloguePause.json'
pause.write_text('{"paused":true}')
assert HasCapturePause([entry])
assert not HasCapturePause([dict(entry, historical=True)])
pool_run = directory / 'PoolPaused'
(pool_run / 'State').mkdir(parents=True)
(pool_run / 'State/pauses.json').write_text(json.dumps({'pools': {'authoring-solidworks': {'reason': 'native canary'}}}))
assert HasCapturePause([dict(entry, run=str(pool_run))])
assert not HasCapturePause([dict(entry, run=str(pool_run), historical=True)])
print('passed filesystem seven five three incident one ladder memory projection sealed wait and operator pause controls')
