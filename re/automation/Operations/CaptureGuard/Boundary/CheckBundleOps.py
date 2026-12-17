import ast
import hashlib
import importlib.util
import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent), str(here.parents[2])]
from CustodyBoundary import BoundaryMutex

from CheckSeedCoverage import prepare, populate, worker

GiB = 1024**3
OLD = {'GuardCombined.py': b'old guard\n', 'ParallelHost.py': b'old parallel host\n', 'MemoryAdmission.py': b'memory admission\n'}
CANDIDATE = b'''import json, os, pathlib, sys, time
runtime = pathlib.Path(sys.argv[1])
end = json.loads((runtime / 'CandidateEnd.json').read_bytes())
time.sleep(4)
status = json.loads((runtime / 'Status.json').read_bytes())
status.update(end, pid=os.getpid())
(runtime / 'Status.json').write_text(json.dumps(status))
'''
RESTORED = b'''import json, os, pathlib, time
time.sleep(4)
(pathlib.Path(__file__).parent / 'Restored.json').write_text(json.dumps(dict(pid=os.getpid())))
'''
NEW = {'GuardCombined.py': b'import CustodyGuard\n', 'ParallelHost.py': b'new parallel host\n', 'MemoryAdmission.py': b'memory admission\n',
    'HostJournal.py': b'journal\n', 'HostRecovery.py': b'recovery\n', 'HostReclassify.py': b'reclassify\n', 'KnownWer.py': b'wer\n',
    'WerEvents.ps1': b'events\n', 'PassingSuccessor.py': b'successor\n', 'CustodyLauncher.py': CANDIDATE, 'AutoGate.py': b'gate\n'}
ROLLBACK_GUARD = b'import json\nfrom ParallelHost import ParallelHost\nfrom PassingSuccessor import SelectBases\nfrom MemoryAdmission import ProjectMemory\n'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def ledger(run, pending=0):
    (run / 'Store').mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(run / 'Store/ledger.sqlite3') as connection:
        connection.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,kind TEXT,state TEXT,result TEXT,definition TEXT)')
        connection.execute('CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY,ended REAL)')
        for index in range(pending):
            connection.execute('INSERT INTO jobs VALUES (?,?,?,?,?)', ('capture:' + str(index), 'capture.catalogue.solidworks.batch', 'queued', None, '{}'))
    connection.close()


def budget():
    peak = 9 * GiB
    return dict(schema_version=1, reserve_bytes=6 * GiB, per_worker_bytes=(peak * 5 + 3 * 4 - 1) // 12, sealed_wait_seconds=600,
        safety_numerator=5, safety_denominator=4, observations=[dict(group_peak_bytes=peak, concurrent_workers=3)])


class Fixture:
    def __init__(self, root, name, *, pending=0, real=False):
        self.home = root / name
        self.runtime = self.home / 'RuntimeGuard'
        self.stage = self.runtime / 'CeilingRecoveryStage' / 'CombinedPin-fixture'
        for folder in ('Files', 'Old'):
            (self.stage / folder).mkdir(parents=True)
        shutil.copyfile(here / 'BundleOps.py', self.stage / 'BundleOps.py')
        for name, raw in NEW.items():
            (self.stage / 'Files' / name).write_bytes(raw)
        for name, raw in OLD.items():
            (self.stage / 'Old' / name).write_bytes(raw)
            (self.runtime / name).write_bytes(raw)
        (self.stage / 'RollbackGuard.py').write_bytes(ROLLBACK_GUARD)
        (self.stage / 'Reclassification.json').write_text('{}')
        fallback = json.dumps(dict(schema_version=3, selected='reduced')).encode()
        (self.runtime / 'ParallelHostFallback.json').write_bytes(fallback)
        self.old_source = self.home / 'OldSource'
        self.old_source.mkdir()
        self.run = self.home / 'Run15'
        ledger(self.run, pending)
        deployment = dict(source_root=str(self.old_source), source_pin='3' * 40, generated_host_policy={}, memory_admission=budget(), cohorts=[])
        (self.runtime / 'CombinedDeployment.json').write_text(json.dumps(deployment))
        (self.runtime / 'Stop.json').write_text(json.dumps(dict(reason='reviewed combined candidate admission only drain', candidate='8' * 40)))
        runtime_files = {name: dict(old_sha256=digest(OLD[name]) if name in OLD else None, new_sha256=digest(raw)) for name, raw in NEW.items()}
        from RoutineFixture import source_revision
        pin = source_revision(self.stage)
        manifest = dict(candidate_pin=pin, pr_url='fixture', runtime_files=runtime_files, bundle_files={}, fallback_sha256=digest(fallback),
            accepted_stop_candidates=['8' * 40, pin])
        (self.stage / 'Manifest.json').write_text(json.dumps(manifest))
        self.status = dict(status='settled', reason='operator stopped admission', cohorts=[dict(name='Run15', run=str(self.run), hashes={})])
        self.free = 64 * GiB
        self.creates = []
        self.fail_creates = 0
        self.reclassify_error = None
        self.mutexes = {}
        self.real = real
        (self.runtime / 'RunGuardRestored.py').write_bytes(RESTORED)
        (self.runtime / 'Status.json').write_text(json.dumps(self.status))
        shutil.copyfile(here / 'CopyStatus.ps1', self.stage / 'CopyStatus.ps1')
        self.ops = self.load()

    def load(self):
        spec = importlib.util.spec_from_file_location('BundleOps' + uuid.uuid4().hex, self.stage / 'BundleOps.py')
        ops = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ops)
        ops.ReadSolidPins=lambda pin,source: [dict(path="fixture")]
        from CheckSeedCoverage import fixture_native
        ops.verify_native=fixture_native
        fixture = self
        suffix = uuid.uuid4().hex

        class Mutex(BoundaryMutex):
            def __init__(self, name):
                super().__init__(name + '.Check' + suffix)
                fixture.mutexes[name] = self

        def status_copy():
            target = fixture.stage / ('Status.' + uuid.uuid4().hex + '.json')
            target.write_text(json.dumps(fixture.status))
            return json.loads(target.read_bytes()), target

        def create(command, directory):
            assert fixture.mutexes['Local\\KitResearchGuardLauncher'].held, 'launcher custody released before Create returned'
            assert not fixture.mutexes['Local\\KitResearchControllerOracle'].held, 'oracle retained across launch'
            fixture.creates.append(command)
            if fixture.fail_creates:
                fixture.fail_creates -= 1
                raise RuntimeError('fixture Create failure')
            return dict(return_value=0, pid=4242, command=command, directory=str(directory))

        def reclassify(policy, directory, budget):
            if fixture.reclassify_error:
                raise ValueError(fixture.reclassify_error)
            path = pathlib.Path(directory) / 'ParallelHostFallback.json'
            current = json.loads(path.read_bytes())
            if current.get('kind') == 'historical_host_reclassification':
                return current
            receipt = dict(kind='historical_host_reclassification', selected='serial' if fixture.free < 13 * GiB else 'expanded', history=[current])
            path.write_text(json.dumps(receipt))
            return receipt

        real_processes = ops.processes
        if fixture.real:
            ops.processes = lambda: [row for row in real_processes() if str(fixture.home).lower() in row['command'].lower()]
            ops.BoundaryMutex = Mutex
            return ops
        ops.status_copy = status_copy
        ops.processes = lambda: []
        ops.memory = lambda: fixture.free
        ops.create = create
        ops.reclassify = reclassify
        ops.verify_bundle = lambda: None
        ops.BoundaryMutex = Mutex
        return ops

    def runtime_bytes(self):
        return {path.name: path.read_bytes() for path in sorted(self.runtime.iterdir()) if path.is_file()}

    def rolled_back(self):
        assert (self.runtime / 'GuardCombined.py').read_bytes() == ROLLBACK_GUARD
        for name in ('ParallelHost.py', 'HostJournal.py', 'HostRecovery.py', 'HostReclassify.py', 'KnownWer.py', 'MemoryAdmission.py', 'WerEvents.ps1', 'PassingSuccessor.py'):
            assert (self.runtime / name).read_bytes() == NEW[name], name
        for node in ast.walk(ast.parse(ROLLBACK_GUARD)):
            if isinstance(node, ast.ImportFrom) and (self.stage / 'Files' / (node.module + '.py')).exists():
                assert (self.runtime / (node.module + '.py')).exists(), 'rollback guard import missing from runtime ' + node.module
        assert not (self.runtime / 'Stop.json').exists()
        assert json.loads((self.runtime / 'CombinedDeployment.json').read_bytes())['source_root'] == str(self.old_source)
        assert self.ops.verify_runtime() == 'rolled_back'
        assert self.ops.archived_sentinels()

    def launches(self):
        rows = []
        for attempt in sorted((self.stage / 'Launches').iterdir()):
            assert (attempt / 'Intent.json').exists()
            rows.append(json.loads((attempt / 'Result.json').read_bytes()))
        return rows


def RealCreate(directory, worktree):
    fixture = Fixture(directory, 'RealCreate')
    spec = importlib.util.spec_from_file_location('BundleOpsReal', fixture.stage / 'BundleOps.py')
    ops = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ops)
    command = 'cmd.exe /c ping -n 4 127.0.0.1'
    result = ops.create(command, worktree)
    assert result['return_value'] == 0 and result['pid'] > 0 and result['command'] == command
    exit_only = ops.create.__globals__['win32com'].client.GetObject('winmgmts:root/cimv2').Get('Win32_Process')
    parameters = exit_only.Methods_('Create').InParameters.SpawnInstance_()
    parameters.Properties_.Item('CommandLine').Value = 'cmd.exe /c exit 0'
    parameters.Properties_.Item('CurrentDirectory').Value = str(worktree)
    exit_result = exit_only.ExecMethod_('Create', parameters)
    exit_code = int(exit_result.Properties_.Item('ReturnValue').Value)
    exit_pid = int(exit_result.Properties_.Item('ProcessId').Value)
    assert exit_code == 0 and exit_pid > 0
    return dict(verified=result, exit_zero=dict(return_value=exit_code, pid=exit_pid, command='cmd.exe /c exit 0', directory=str(worktree)))


def until(predicate, seconds=60):
    end = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() > end:
            raise AssertionError('condition not reached')
        time.sleep(.2)


def RealCandidateFailure(directory, end):
    fixture = Fixture(directory, 'RealCandidate' + end['status'].capitalize(), real=True)
    ops = fixture.ops
    ops.verify_bundle = lambda: None
    ops.memory = lambda: 64 * GiB
    reclassified = []
    ops.reclassify = lambda policy, folder, budget: reclassified.append(folder) or dict(selected='fixture')
    populate(fixture)
    (fixture.runtime / 'CandidateEnd.json').write_text(json.dumps(end))
    ops.install()
    launched = ops.launch()
    assert launched['return_value'] == 0 and 'CustodyLauncher.py' in launched['command']
    before = fixture.runtime_bytes()
    try:
        ops.rollback()
    except AssertionError as error:
        assert 'still owns the boundary' in str(error), error
    else:
        raise AssertionError('rollback ignored a live candidate guard process')
    assert fixture.runtime_bytes() == before
    until(lambda: not ops.processes())
    status = json.loads((fixture.runtime / 'Status.json').read_bytes())
    assert status['status'] == end['status'] and status['reason'] == end['reason']
    restored = ops.rollback()
    assert restored['return_value'] == 0 and 'RunGuardRestored.py' in restored['command']
    fixture.rolled_back()
    until(lambda: (fixture.runtime / 'Restored.json').exists())
    dummy = subprocess.Popen([sys.executable, '-B', '-c', 'import time;time.sleep(60)', str(fixture.runtime / 'GuardCombined.py')])
    try:
        until(lambda: any(row['pid'] == dummy.pid for row in ops.processes()))
        try:
            ops.relaunch()
        except AssertionError as error:
            assert 'still owns the boundary' in str(error), error
        else:
            raise AssertionError('relaunch ignored a live process naming GuardCombined.py')
    finally:
        dummy.terminate()
        dummy.wait(timeout=30)


def RealReclassify(directory):
    from KnownWer import Record
    from ParallelHost import ParallelHost
    fixture = Fixture(directory, 'RealReclassify')
    hosts = fixture.home / 'Hosts'
    hosts.mkdir()
    policy = {}
    for name, count in (('serial', 1), ('reduced', 3), ('parallel', 5), ('expanded', 7)):
        (hosts / (name + '.json')).write_text(json.dumps(dict(desktop_workers=count, desktop_group_size=1, desktop_schedule='staggered',
            desktop_oracle_wait_seconds=1800, verification_mode='fresh_process')))
        policy[name] = Record(hosts / (name + '.json'))
    capture = fixture.home / 'Run11/NativeAttempts/job/Capture'
    (capture / 'first').mkdir(parents=True)
    (capture / 'DesktopSchedule.json').write_text(json.dumps(dict(status='failed')))
    (capture / 'first/Lifetime.json').write_text(json.dumps(dict(unexpected_native_exit=False, exit_observed=True, forced_stop=True,
        native_exit_code=None, failure='owned cleanup', manifest_sha256='0' * 64, phase='startup')))
    lifetime, schedule = Record(capture / 'first/Lifetime.json'), Record(capture / 'DesktopSchedule.json')
    drop = dict(schema_version=3, cohort='Run11', selected=policy['reduced'], failed_host=policy['parallel'], incident_needs_repair=False,
        evidence=dict(lifetime=lifetime['path'], lifetime_sha256=lifetime['sha256'], schedule=schedule['path'], schedule_sha256=schedule['sha256']), history=[])
    (fixture.runtime / 'ParallelHostFallback.json').write_text(json.dumps(drop, indent=2))
    previous = digest((fixture.runtime / 'ParallelHostFallback.json').read_bytes())
    (fixture.stage / 'Reclassification.json').write_text(json.dumps(dict(kind='historical_host_reclassification', owner='fixture',
        reason='planned owned cleanup', previous_sha256=previous, drops=[dict(classification='non_exit_startup_observation', lifetime=lifetime, schedule=schedule)])))
    deployment = json.loads((fixture.runtime / 'CombinedDeployment.json').read_bytes())
    deployment['generated_host_policy'] = policy
    (fixture.runtime / 'CombinedDeployment.json').write_text(json.dumps(deployment))
    manifest = json.loads((fixture.stage / 'Manifest.json').read_bytes())
    manifest['fallback_sha256'] = previous
    (fixture.stage / 'Manifest.json').write_text(json.dumps(manifest))
    ops = fixture.load()
    spec = importlib.util.spec_from_file_location('BundleOpsReal' + uuid.uuid4().hex, fixture.stage / 'BundleOps.py')
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    ops.reclassify = real.reclassify
    real.memory = lambda: fixture.free
    ops.memory = real.memory
    populate(fixture)
    before = fixture.runtime_bytes()
    fixture.free = 8 * GiB
    try:
        ops.install()
    except AssertionError as error:
        assert 'even one native worker' in str(error), error
    else:
        raise AssertionError('install accepted memory below one worker')
    assert fixture.runtime_bytes() == before and not (fixture.stage / 'InstalledArchive').exists()
    fixture.free = 10 * GiB
    ops.install()
    host = ParallelHost(policy, fixture.runtime)
    assert host.fallback['kind'] == 'historical_host_reclassification' and host.fallback['selected'] == policy['expanded']
    assert host.select(free_memory_bytes=10 * GiB, budget=budget()) == (None, None)
    assert host.select(free_memory_bytes=64 * GiB, budget=budget())[1] == policy['expanded']
    assert host.fallback['selected'] == policy['expanded']


def LauncherHandoff(directory):
    name = 'Local\\KitBundleOpsHandoff' + uuid.uuid4().hex
    parent = BoundaryMutex(name)
    assert parent.acquire()
    child = subprocess.Popen([sys.executable, '-B', '-c',
        'import sys;sys.path.insert(0,sys.argv[1]);from CustodyBoundary import BoundaryMutex;from CustodyLauncher import HANDOFF_MS;'
        'mutex=BoundaryMutex(sys.argv[2]);print(mutex.acquire(0),mutex.acquire(HANDOFF_MS));mutex.close()', str(here.parent), name],
        stdout=subprocess.PIPE, text=True)
    time.sleep(1.5)
    parent.close()
    output, _ = child.communicate(timeout=60)
    assert child.returncode == 0 and output.split() == ['False', 'True'], output


def Main(directory, worktree):
    directory.mkdir(parents=True)
    passed = []

    for name, extra in (('DrainedOnly', {}), ('CanaryRejected', {'CanaryResult.json': '{"rejected":1}'}),
            ('SeedFailed', {'CanaryAccepted.json': '{}', 'Run16.stderr.log': 'seed failed'})):
        fixture = Fixture(directory, name, pending=2)
        for filename, text in extra.items():
            (fixture.stage / filename).write_text(text)
        fixture.ops.rollback()
        fixture.rolled_back()
        assert len(fixture.launches()) == 1 and fixture.launches()[0]['pid'] == 4242
        assert 'RunGuardRestored.py' in fixture.creates[0]
        passed.append('RollbackFrom' + name)

    fixture = Fixture(directory, 'RerunAfterLaunchFailure')
    fixture.fail_creates = 1
    try:
        fixture.ops.rollback()
    except RuntimeError:
        pass
    else:
        raise AssertionError('fixture launch failure was not raised')
    fixture.rolled_back()
    fixture.ops.rollback()
    fixture.rolled_back()
    assert len(list((fixture.stage / 'Rollbacks').glob('*/Receipt.json'))) == 2
    results = fixture.launches()
    assert len(results) == 2 and 'error' in results[0] and results[1]['pid'] == 4242
    fixture.fail_creates = 1
    try:
        fixture.ops.relaunch()
    except RuntimeError:
        pass
    fixture.ops.relaunch()
    results = fixture.launches()
    assert len(results) == 4 and [('error' in row) for row in results] == [True, False, True, False]
    assert all('RunGuardRestored.py' in command for command in fixture.creates)
    passed.extend(['RollbackRerunIsIdempotent', 'RelaunchAfterRollbackRetainsEveryAttempt'])

    fixture = Fixture(directory, 'InstallPartWay')
    archive = fixture.stage / 'InstalledArchive'
    archive.mkdir()
    for name in [*NEW, 'CombinedDeployment.json', 'ParallelHostFallback.json', 'Stop.json']:
        if (fixture.runtime / name).exists():
            shutil.copyfile(fixture.runtime / name, archive / name)
    for name in ('GuardCombined.py', 'ParallelHost.py', 'AutoGate.py', 'CustodyLauncher.py'):
        (fixture.runtime / name).write_bytes(NEW[name])
    fixture.ops.rollback()
    fixture.rolled_back()
    retained = next((fixture.stage / 'Rollbacks').glob('*/Retained'))
    assert (retained / 'GuardCombined.py').read_bytes() == NEW['GuardCombined.py']
    passed.append('RollbackFromInstallPartWayRetainsLiveGuard')

    fixture = Fixture(directory, 'InstalledLaunchFailed')
    populate(fixture)
    fixture.ops.install()
    assert fixture.ops.verify_runtime() == 'installed' and not (fixture.runtime / 'Stop.json').exists()
    fixture.fail_creates = 1
    try:
        fixture.ops.launch()
    except RuntimeError:
        pass
    fixture.status = dict(fixture.status, status='running', reason='guard exited before publication')
    fixture.ops.relaunch()
    results = fixture.launches()
    assert len(results) == 2 and 'error' in results[0] and results[1]['pid'] == 4242
    assert all('CustodyLauncher.py' in command for command in fixture.creates)
    passed.append('RelaunchAfterInstalledLaunchFailure')
    fixture.ops.rollback()
    fixture.rolled_back()
    assert (fixture.runtime / 'ParallelHost.py').read_bytes() == NEW['ParallelHost.py']
    assert (fixture.runtime / 'AutoGate.py').exists()
    passed.append('RollbackAfterInstalledLaunchFailure')

    fixture = Fixture(directory, 'PrecheckRefusal')
    populate(fixture)
    before = fixture.runtime_bytes()
    fixture.reclassify_error = 'reclassification evidence changed'
    try:
        fixture.ops.install()
    except ValueError as error:
        assert str(error)==fixture.reclassify_error,error
    else:
        raise AssertionError('install accepted invalid reclassification evidence')
    assert fixture.runtime_bytes()==before and not (fixture.stage/'InstalledArchive').exists()
    try:
        fixture.ops.rollback()
    except ValueError as error:
        assert str(error)=='reclassification evidence changed', error
    else:
        raise AssertionError('reclassification failure was not raised')
    assert fixture.runtime_bytes() == before and not list((fixture.stage / 'Rollbacks').glob('*'))
    passed.append('RollbackPrecheckLeavesRuntimeUntouched')

    fixture = Fixture(directory, 'NoAdmittedRung')
    fixture.free = 2 * GiB
    before = fixture.runtime_bytes()
    try:
        fixture.ops.rollback()
    except AssertionError as error:
        assert 'even one native worker' in str(error), error
    else:
        raise AssertionError('rollback accepted memory below one worker')
    assert fixture.runtime_bytes() == before and not list((fixture.stage / 'Rollbacks').glob('*'))
    fixture.free = 64 * GiB
    fixture.ops.rollback()
    fixture.rolled_back()
    passed.append('RollbackRefusesBelowOneWorkerUntouched')

    fixture = Fixture(directory, 'MissingSentinel')
    (fixture.runtime / 'Stop.json').unlink()
    before = fixture.runtime_bytes()
    try:
        fixture.ops.rollback()
    except AssertionError as error:
        assert 'lacks its reviewed drain sentinel' in str(error), error
    else:
        raise AssertionError('rollback without a reviewed sentinel was accepted')
    assert fixture.runtime_bytes() == before
    passed.append('RollbackRefusesWithoutSentinel')

    fixture = Fixture(directory, 'NoncooperativePending', pending=3)
    populate(fixture)
    before = fixture.runtime_bytes()
    try:
        fixture.ops.install()
    except AssertionError as error:
        assert 'pending or queued capture batches' in str(error), error
    else:
        raise AssertionError('install accepted a noncooperative cohort with pending batches')
    assert fixture.runtime_bytes() == before and not (fixture.stage / 'InstalledArchive').exists()
    fixture.status['cohorts'][0]['historical'] = True
    fixture.ops.install()
    passed.append('InstallRefusesNoncooperativePendingCohort')

    fixture = Fixture(directory, 'SeedMemory')
    host = prepare(fixture)
    commands = []

    class Completed:
        returncode = 0
        stdout = ''
        stderr = ''

    def run(command, **kwargs):
        commands.append(command)
        run_dir = pathlib.Path(command[command.index('--directory') + 1])
        worker(run_dir,command[command.index('--capture-mode')+1],host,fixture.ops.MANIFEST['candidate_pin'],'valid')
        fixture.free = 7 * GiB
        return Completed()

    before_seed = fixture.runtime_bytes()
    original_run = subprocess.run
    fixture.ops.subprocess.run = run
    try:
        fixture.ops.seed()
    except AssertionError as error:
        assert 'measured reserve' in str(error), error
    else:
        raise AssertionError('second seed cohort ignored fresh memory refusal')
    finally:
        fixture.ops.subprocess.run = original_run
    assert fixture.runtime_bytes()==before_seed and not (fixture.stage/'InstalledArchive').exists()
    decisions = [json.loads(path.read_bytes()) for path in sorted((fixture.stage / 'SeedAdmission').glob('*.json'))]
    assert len(commands) == 1 and [row['admitted'] for row in decisions] == [True, False]
    assert commands[0][commands[0].index('--reserved-memory-mib') + 1] == '6144'
    passed.append('SeedRechecksMemoryPerCohortWithSixGiBReserve')

    for end in (dict(status='failed', reason='candidate startup refused'), dict(status='running', reason='candidate hard killed'),
            dict(status='settled', reason='no eligible native work remains')):
        RealCandidateFailure(directory, end)
        passed.append('RealRollbackAfterCandidate' + end['status'].capitalize())
    RealReclassify(directory)
    passed.extend(['RealReclassifyKeepsEvidenceCeilingAtLowMemory', 'PrecheckRefusesBelowOneWorker'])
    LauncherHandoff(directory)
    passed.append('CustodyLauncherWaitsForLauncherHandoff')
    proof = RealCreate(directory, worktree)
    (directory / 'CreateProof.json').write_text(json.dumps(proof, indent=2))
    passed.append('RealWin32ProcessCreateVerifiesPid')
    print(json.dumps(proof))
    assert len(passed) == 20, passed
    print('passed 20 bundle deployment scenarios: ' + ', '.join(passed))


if __name__ == '__main__':
    Main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else here)
