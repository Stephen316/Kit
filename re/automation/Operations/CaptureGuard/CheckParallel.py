import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

from ParallelHost import ParallelHost
from PatchParallel import PatchParallel


def CheckParallel():
    with tempfile.TemporaryDirectory() as temporary:
        root = pathlib.Path(temporary)
        host = {'desktop_workers': 1, 'desktop_group_size': 1,
                'desktop_schedule': 'staggered', 'desktop_oracle_wait_seconds': 1800,
                'verification_mode': 'fresh_process'}
        policy = {}
        for name, workers in [('serial', 1), ('parallel', 5)]:
            path = root / (name + '.json')
            path.write_text(json.dumps(dict(host, desktop_workers=workers)))
            policy[name] = {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        (root / 'Policy.json').write_text(json.dumps(policy))
        run = root / 'Run'
        capture = run / 'Catalogue/NativeAttempts/attempt/Capture'
        phase = capture / 'first-phase'
        phase.mkdir(parents=True)
        schedule = capture / 'DesktopSchedule.json'
        schedule.write_text(json.dumps({'status': 'failed'}))
        life = phase / 'Lifetime.json'
        life.write_text(json.dumps({'failure': 'native worker failed', 'attached': 123,
                                    'unexpected_native_exit': True}))
        entry = {'name': 'Generated', 'run': str(run), 'generated_host': policy['parallel']}
        (root / 'Entries.json').write_text(json.dumps([entry]))
        driver = """import json,pathlib,sys
from ParallelHost import ParallelHost
root=pathlib.Path(sys.argv[1])
policy=ParallelHost(json.loads((root/'Policy.json').read_bytes()),root)
policy.observe(json.loads((root/'Entries.json').read_bytes()))
print(policy.select()[1]['path'])
"""
        script = pathlib.Path(__file__).parent / 'ParallelHost.py'
        runner = root / 'Probe.py'
        runner.write_text('import sys\nsys.path.insert(0,' + repr(str(script.parent)) + ')\n' + driver)
        command = [sys.executable, '-B', str(runner), str(root)]
        assert subprocess.check_output(command, text=True).strip() == policy['parallel']['path']
        assert not (root / 'ParallelHostFallback.json').exists()
        life.write_text(json.dumps({'failure': 'native worker failed', 'worker_exit_code': 1}))
        (phase / 'Worker.log').write_text('Owned SOLIDWORKS automation unavailable global_rot=0 owned_rot=0 rejected_calls=0 process_exited=False')
        unselected = dict(entry, generated_host=policy['serial'])
        ParallelHost(policy, root).observe([unselected])
        assert not (root / 'ParallelHostFallback.json').exists()
        assert subprocess.check_output(command, text=True).strip() == policy['serial']['path']
        attachment = json.loads((root / 'ParallelHostFallback.json').read_bytes())
        assert attachment['evidence']['reason'] == 'owned attachment failure'
    with tempfile.TemporaryDirectory() as temporary:
        root = pathlib.Path(temporary)
        for name, record in policy.items():
            path = root / (name + '.json')
            path.write_text(json.dumps(dict(host, desktop_workers=1 if name == 'serial' else 5)))
            record.update(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        (root / 'Policy.json').write_text(json.dumps(policy))
        capture = root / 'Run/Catalogue/NativeAttempts/attempt/Capture'
        phase = capture / 'first-phase'
        phase.mkdir(parents=True)
        schedule = capture / 'DesktopSchedule.json'
        schedule.write_text(json.dumps({'status': 'failed'}))
        life = phase / 'Lifetime.json'
        entry.update(run=str(root / 'Run'), generated_host=policy['parallel'])
        (root / 'Entries.json').write_text(json.dumps([entry]))
        runner = root / 'Probe.py'
        runner.write_text('import sys\nsys.path.insert(0,' + repr(str(script.parent)) + ')\n' + driver)
        command = [sys.executable, '-B', str(runner), str(root)]
        life.write_text(json.dumps({'failure': 'native worker failed', 'unexpected_native_exit': True}))
        assert subprocess.check_output(command, text=True).strip() == policy['serial']['path']
        receipt = (root / 'ParallelHostFallback.json').read_bytes()
        schedule.write_text(json.dumps({'status': 'completed'}))
        assert subprocess.check_output(command, text=True).strip() == policy['serial']['path']
        assert (root / 'ParallelHostFallback.json').read_bytes() == receipt
        pathlib.Path(policy['parallel']['path']).write_text('{}')
        assert subprocess.run(command, capture_output=True).returncode != 0
        assert (root / 'ParallelHostFallback.json').read_bytes() == receipt
    if len(sys.argv) > 1:
        source = pathlib.Path(sys.argv[1]).read_text()
        patched = PatchParallel(source)
        compile(patched, '<parallel guard>', 'exec')
        for control in ("memory<7*1024*1024", "len(children)<2", "pending<=3", "native_pending==0 and progress", "total>state['last_refill_completed']", "'--reserved-memory-mib','5120'"):
            assert source.count(control) == patched.count(control) == 1, control
        try:
            PatchParallel(patched)
        except ValueError:
            pass
        else:
            raise AssertionError('patch must refuse already patched source')
    print(json.dumps({'process_policy_smoke': 'passed', 'checks': [
        'post attachment failure keeps parallel', 'pre attachment native exit selects serial',
        'fallback survives fresh process', 'receipt remains unchanged', 'host mutation refuses startup']}))


if __name__ == '__main__':
    CheckParallel()
