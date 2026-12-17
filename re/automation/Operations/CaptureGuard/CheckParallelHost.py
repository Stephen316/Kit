import hashlib
import json
import pathlib
import sys

from ParallelHost import ParallelHost

directory = pathlib.Path(sys.argv[1])
directory.mkdir()
policy = {}
for name, workers in (('serial', 1), ('reduced', 3), ('parallel', 5)):
    path = directory / (name + '.json')
    path.write_text(json.dumps(dict(desktop_workers=workers, desktop_group_size=1, desktop_schedule='staggered', desktop_oracle_wait_seconds=1800, verification_mode='fresh_process')))
    policy[name] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
host = ParallelHost(policy, directory)
assert host.select()[1] == policy['parallel']
entries = []
for index, rung in enumerate(('parallel', 'reduced')):
    run = directory / ('Run' + str(index))
    capture = run / 'NativeAttempts/attempt/Capture'
    worker = capture / 'worker'
    worker.mkdir(parents=True)
    (capture / 'DesktopSchedule.json').write_text(json.dumps(dict(status='failed')))
    lifetime = worker / 'Lifetime.json'
    lifetime.write_text(json.dumps(dict(failure='Create typed revolution', attached=True)))
    entry = dict(name=run.name, run=str(run), generated_host=policy[rung])
    entries.append(entry)
    host.observe(entries)
    assert host.select()[1] == policy[rung]
    lifetime.write_text(json.dumps(dict(failure='startup rejected', attached=None, retry_kind='native_exit', unexpected_native_exit=True, exit_observed=True)))
    host.observe(entries)
    expected = policy['reduced' if rung == 'parallel' else 'serial']
    assert host.select()[1] == expected
    host = ParallelHost(policy, directory)
    assert host.select()[1] == expected
    host.observe(entries)
    assert host.select()[1] == expected
assert host.fallback['incident_needs_repair'] is True
assert host.fallback['history'][0]['selected'] == policy['reduced']
assert len(list(directory.glob('ParallelHostFallback.*Z.json'))) == 1
print('passed real filesystem host ladder five to three to incident one without false cut fallback or automatic promotion')
