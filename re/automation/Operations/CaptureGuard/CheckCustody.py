import datetime
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import time
import uuid
import hashlib


def write(path, value):
    path.write_text(json.dumps(value))


def remove(path):
    for _ in range(100):
        try:
            path.unlink()
            return
        except PermissionError:
            time.sleep(.02)
    path.unlink()


def wait(path):
    end = time.monotonic() + 12
    while not path.exists():
        if time.monotonic() > end:
            raise AssertionError('missing process event: ' + str(path))
        time.sleep(.02)
    return json.loads(path.read_bytes())


def fixture(folder):
    from CustodyGuard import CustodyGuard
    from CustodyBoundary import BoundaryMutex
    from RecoveryHook import RecoveryHook
    launcher = BoundaryMutex('Local\\KitCustodyLauncherTest' + folder.name)
    assert launcher.acquire()
    gate = CustodyGuard(folder / 'Gate', folder / 'Cohorts',
                        lambda: ([(1, 'sldworks.exe', '', '')] if (folder / 'Native.json').exists() else [])
                        + ([tuple(json.loads((folder / 'ChildProcess.json').read_bytes()))] if (folder / 'ChildProcess.json').exists() else []),
                        oracle='Local\\KitCustodyTest' + folder.name, launcher=launcher,
                        commit_root=folder / 'Runtime', max_overrun_seconds=1)
    write(folder / 'Ready.json', dict(identity=gate.identity))
    hook = RecoveryHook(folder / 'RecoveryService.json', gate)
    while not (folder / 'Exit.json').exists():
        state = dict(cohorts=[dict(name='Run12', run=str(folder / 'Cohorts/Run12'))])
        hook.tick(state)
        held = gate.safe_tick(state, 1 if (folder / 'Supervisor.json').exists() else 0)
        if not held:
            with (folder / 'Launches.jsonl').open('a') as output:
                output.write(json.dumps(dict(at=time.time())) + '\n')
        time.sleep(.02)
    gate.close()
    launcher.close()


def mutex_fixture(folder):
    from CustodyBoundary import BoundaryMutex
    mutex = BoundaryMutex('Local\\KitCustodyTest' + folder.name)
    assert mutex.acquire()
    write(folder / 'MutexHeld.json', {})
    end = time.monotonic() + 15
    while not (folder / 'MutexRelease.json').exists() and time.monotonic() < end:
        time.sleep(.02)
    mutex.close()


def check(folder):
    from CustodyClient import CustodyClient
    folder.mkdir()
    run = folder / 'Cohorts/Run12/Store'
    run.mkdir(parents=True)
    db = sqlite3.connect(run / 'ledger.sqlite3')
    db.execute('CREATE TABLE attempts (ended REAL)')
    db.execute('INSERT INTO attempts VALUES (NULL)')
    db.commit()
    write(folder / 'Supervisor.json', {})
    stage = folder / 'Stage'
    stage.mkdir()
    write(folder / 'RecoveryService.json', dict(armed=False, stage=str(stage)))
    child = subprocess.Popen([sys.executable, '-B', __file__, 'fixture', str(folder)])
    try:
        wait(folder / 'Ready.json')
        client = CustodyClient(folder / 'Gate')
        mutex_child = subprocess.Popen([sys.executable, '-B', __file__, 'mutex', str(folder)])
        wait(folder / 'MutexHeld.json')
        request = client.request(owner='process-check', after='Run12', before='Run13', lease_seconds=.5, wait_seconds=5)
        time.sleep(.15)
        assert not (request / 'Held.json').exists(), 'open supervisor acknowledged'
        db.execute('UPDATE attempts SET ended=1')
        db.commit()
        (folder / 'Supervisor.json').rename(folder / 'SupervisorEnded.json')
        write(folder / 'Native.json', {})
        time.sleep(.15)
        assert not (request / 'Held.json').exists(), 'native owner acknowledged'
        (folder / 'Native.json').rename(folder / 'NativeEnded.json')
        time.sleep(.1)
        assert not (request / 'Held.json').exists(), 'occupied oracle acknowledged'
        write(folder / 'MutexRelease.json', {})
        mutex_child.wait(timeout=10)
        assert mutex_child.returncode == 0
        held = wait(request / 'Held.json')
        assert held['open_attempts'] == 0 and held['native_processes'] == []
        before = (folder / 'Launches.jsonl').read_bytes() if (folder / 'Launches.jsonl').exists() else b''
        time.sleep(.1)
        assert ((folder / 'Launches.jsonl').read_bytes() if (folder / 'Launches.jsonl').exists() else b'') == before
        wait(request / 'Expired.json')
        time.sleep(.1)
        assert (folder / 'Launches.jsonl').read_bytes() != before, 'expiry did not restore admission'
        second = client.request(owner='process-check', after='Run12', before='Run13', lease_seconds=2, wait_seconds=5)
        wait(second / 'Held.json')
        client.begin(second)
        wait(second / 'Working0.json')
        client.rehold(second)
        assert client.inspect(second)['mutex_held'] is True
        runtime = folder / 'Runtime'
        archive = runtime / 'ParallelHostTransitions'
        archive.mkdir(parents=True)
        previous = json.dumps(dict(selected=3)).encode()
        prior_pin = hashlib.sha256(previous).hexdigest()
        transition = json.dumps(dict(kind='measured_recovery', previous_sha256=prior_pin,
                                    selected=5, history=[json.loads(previous)])).encode()
        pin = hashlib.sha256(transition).hexdigest()
        (runtime / 'ParallelHostFallback.json').write_bytes(previous)
        (runtime / 'ParallelHostFallback.recovery.next.json').write_bytes(transition)
        (archive / (prior_pin + '.json')).write_bytes(previous)
        (archive / (pin + '.json')).write_bytes(transition)
        client.commit(second, 1, dict(previous_sha256=prior_pin, sha256=pin))
        assert (runtime / 'ParallelHostFallback.json').read_bytes() == transition
        client.finish(second)
        wait(second / 'Released.json')
        third = client.request(owner='process-check', after='Run12', before='Run13', lease_seconds=.3, wait_seconds=5)
        wait(third / 'Held.json')
        client.begin(third)
        wait(third / 'Working0.json')
        wait(third / 'Expired.json')
        try:
            client.check(third)
        except RuntimeError:
            pass
        else:
            raise AssertionError('expired client retained custody')
        from CustodyFiles import ProcessCreation, publish
        command = 'python.exe -B RecoveryCanary.py Packet.json'
        created = ProcessCreation(os.getpid())
        cim = (datetime.datetime(1601, 1, 1) + datetime.timedelta(microseconds=created // 10)).strftime('%Y%m%d%H%M%S.%f') + '+000'
        owned_child = folder / 'ChildProcess.json'

        def working(identity_created):
            request = client.request(owner='process-check', after='Run12', before='Run13', lease_seconds=.3, wait_seconds=5)
            wait(request / 'Held.json')
            client.begin(request)
            wait(request / 'Working0.json')
            if identity_created is not None:
                publish(request / 'Child0.json', dict(identity=client.identity, token=request.name, pid=os.getpid(), created=identity_created, command=command))
            return request

        unowned = working(None)
        write(folder / 'Native.json', {})
        wait(unowned / 'Expired.json')
        assert not (unowned / 'Overrun0.json').exists(), 'unowned SOLIDWORKS extended a lease'
        remove(folder / 'Native.json')
        reused = working(created + 10**7)
        write(owned_child, [os.getpid(), 'python.exe', command, cim])
        wait(reused / 'Expired.json')
        assert not (reused / 'Overrun0.json').exists(), 'a different process creation time extended a lease'
        owned = working(created)
        wait(owned / 'Overrun0.json')
        before = (folder / 'Launches.jsonl').read_bytes()
        time.sleep(.5)
        assert not (owned / 'Expired.json').exists(), 'lease expired while its owned child was alive'
        assert (folder / 'Launches.jsonl').read_bytes() == before, 'admission resumed while its owned child was alive'
        wait(owned / 'OverrunIncident0.json')
        time.sleep(.2)
        assert not (owned / 'Expired.json').exists() and (folder / 'Launches.jsonl').read_bytes() == before, 'maximum overrun released an owned child'
        remove(owned_child)
        wait(owned / 'Expired.json')
        finished = working(created)
        write(owned_child, [os.getpid(), 'python.exe', command, cim])
        wait(finished / 'Overrun0.json')
        client.finish(finished)
        wait(finished / 'Released.json')
        assert not (finished / 'Expired.json').exists(), 'finish during overrun was recorded as expiry'
        remove(owned_child)
        bad = client.request(owner='process-check', after='Run12', before='Run13', lease_seconds=-1, wait_seconds=5)
        wait(bad / 'Rejected.json')
        stale = client.request(owner='process-check', after='Run10', before='Run13', lease_seconds=1, wait_seconds=5)
        wait(stale / 'Rejected.json')
        assert not (stage / 'ServiceStarted.json').exists(), 'unarmed hook started work'
        write(folder / 'RecoveryService.json', dict(armed=True, owner='automatic-check', stage=str(stage),
              after='Run12', before='Run13', lease_seconds=1, wait_seconds=3, source_root=None))
        wait(stage / 'ServiceStarted.json')
        end = time.monotonic() + 10
        while not list((folder / 'Gate').glob('*/Released.json')) or len(list((folder / 'Gate').glob('*/Released.json'))) < 2:
            if time.monotonic() > end:
                raise AssertionError('automatic preflight failure did not hand capture back')
            time.sleep(.02)
        assert not list(folder.rglob('*Pause*'))
        print('custody process drain hold release expiry overrun and fencing passed')
    finally:
        db.close()
        write(folder / 'Exit.json', {})
        child.wait(timeout=10)
        assert child.returncode == 0


if __name__ == '__main__':
    if sys.argv[1] == 'fixture':
        fixture(pathlib.Path(sys.argv[2]))
    elif sys.argv[1] == 'mutex':
        mutex_fixture(pathlib.Path(sys.argv[2]))
    else:
        check(pathlib.Path(sys.argv[1]) / uuid.uuid4().hex)
