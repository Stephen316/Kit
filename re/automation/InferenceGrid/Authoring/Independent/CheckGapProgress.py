# SPDX-License-Identifier: MIT
"""Check gap progress with separate processes and interrupted controller boundaries."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'GapProgress.py'
sys.path.insert(0, str(HERE))
from GapProgress import inputs


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def worker(mapping_path):
    # The folder is named instead of the file: an edited argument file would count as another worker.
    mapping = json.loads((Path(mapping_path) / 'worker.json').read_bytes())
    job = os.environ['GAP_JOB']
    with Path(mapping['log']).open('a', encoding='utf-8') as output:
        output.write(job + '\n')
    if job in mapping['fail']:
        return 7
    if mapping.get('sleep'):
        time.sleep(mapping['sleep'])
    path = Path(os.environ['GAP_RESULT']).with_name('evidence.txt')
    path.write_text('offline fixture evidence for ' + job, encoding='utf-8')
    result = {'job': job, 'outcome': 'completed', 'reason': 'fixture evidence recorded',
              'evidence': [{'path': str(path), 'sha256': sha256(path.read_bytes()).hexdigest()}]}
    write(os.environ['GAP_RESULT'], result)
    return 0


def require(value, message):
    if not value:
        raise ValueError(message)


def fixture(root, ranking, selection, count=4):
    root.mkdir(parents=True)
    indices = [i for i, item in enumerate(selection['decisions']) if item['decision'] == 'investigate_reader'][:count]
    indices += [next(i for i, item in enumerate(selection['decisions']) if item['decision'] == 'executable')]
    indices.sort()
    subset = dict(ranking, ranked=[ranking['ranked'][i] for i in indices], parts={})
    subset_selection = dict(selection, decisions=[selection['decisions'][i] for i in indices], batches={}, experiments={})
    ranking_path, selection_path = root / 'Ranking.json', root / 'Selection.json'
    write(ranking_path, subset)
    subset_selection['ranking_sha256'] = sha256(ranking_path.read_bytes()).hexdigest()
    write(selection_path, subset_selection)
    config = {'selection': str(selection_path), 'ranking': str(ranking_path), 'store': str(root / 'store'),
              'stop_marker': str(root / 'Stop.json'), 'timeout_seconds': 60,
              'workers': {'investigate_reader': [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', str(root)]}}
    path = root / 'config.json'
    write(path, config)
    items = inputs(path)[2]
    jobs = [i['id'] for i in items if i['decision'] == 'investigate_reader']
    write(root / 'worker.json', {'log': str(root / 'executions.txt'), 'fail': []})
    return path, jobs


def command(config, action, checkpoint=None, wait=True):
    args = [sys.executable, '-B', str(SCRIPT), '--config', str(config)]
    if checkpoint is not None:
        args += ['--checkpoint-dir', str(checkpoint)]
    args.append(action)
    if not wait:
        return subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    result = subprocess.run(args, capture_output=True, text=True, timeout=90)
    require(result.returncode == 0, 'adapter failed: ' + result.stderr[-1000:])
    return json.loads(result.stdout)


def interrupt(config, root, stage, concurrent=False):
    root.mkdir()
    for previous in ('claim', 'started', 'result', 'settlement'):
        if previous == stage:
            break
        (root / (previous + '.continue')).touch()
    process = command(config, 'wake', root, False)
    deadline = time.monotonic() + 60
    while not (root / stage).exists():
        if process.poll() is not None:
            out, err = process.communicate()
            raise ValueError('adapter exited before ' + stage + ': ' + err[-1000:] + out[-500:])
        if time.monotonic() > deadline:
            process.kill()
            process.communicate()
            raise ValueError('checkpoint timeout: ' + stage)
        time.sleep(.05)
    if stage == 'started':
        log = config.parent / 'executions.txt'
        while not log.exists() or not log.read_text(encoding='utf-8').strip():
            require(time.monotonic() < deadline, 'worker did not start')
            time.sleep(.05)
    if concurrent:
        second = command(config, 'wake')
        require(second['status'] == 'waiting' and len(second['running']) == 1,
                'concurrent wake did not preserve the single claim')
    if sys.platform == 'win32':
        process.kill()
    else:
        os.kill(process.pid, signal.SIGKILL)
    process.communicate(timeout=10)
    require(process.returncode != 0, 'interrupted process unexpectedly succeeded')


def executions(root):
    path = root / 'executions.txt'
    return path.read_text(encoding='utf-8').splitlines() if path.exists() else []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ranking', type=Path, required=True)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    ranking, selection = json.loads(args.ranking.read_bytes()), json.loads(args.selection.read_bytes())
    passed = []
    config, jobs = fixture(root / 'sequence', ranking, selection)
    mapping = json.loads((config.parent / 'worker.json').read_bytes())
    mapping['fail'] = [jobs[1]]
    write(config.parent / 'worker.json', mapping)
    first = command(config, 'wake')
    require(first['discovery']['verified_results'] == 1 and first['next_action']['id'] == jobs[1], 'first success did not progress')
    second = command(config, 'wake')
    require(any(x['id'] == jobs[1] and x['attempts'] == 1 for x in second['blocked'])
            and second['next_action']['id'] == jobs[2], 'local failure blocked the queue')
    interrupt(config, root / 'claim-kill', 'claim', concurrent=True)
    after = command(config, 'wake')
    require(after['discovery']['verified_results'] == 2 and after['status'] == 'waiting'
            and after['wait'] and after['accepted_capabilities'] == 0, 'restart did not advance and wait')
    held = next(x for x in after['blocked'] if x['id'] == jobs[2])
    require(held['attempts'] == 1 and 'interrupted' in held['reason'], 'interrupted claim was repeated')
    require(executions(config.parent) == [jobs[0], jobs[1], jobs[3]], 'duplicate or skipped execution')
    require(any(x['decision'] == 'executable' and 'native owner' in x['reason'] for x in after['blocked']), 'capture was authorized')
    evidence = Path(first['last_verified_progress']['evidence'][0]['path'])
    evidence.write_text('changed after settlement', encoding='utf-8')
    damaged = command(config, 'status')
    require(damaged['discovery']['verified_results'] == 1
            and any(x['id'] == jobs[0] and x['state'] == 'evidence_changed' for x in damaged['blocked']),
            'changed evidence remained verified')
    passed.append('changed evidence is not reported as verified progress')
    passed += ['success, local failure, claim interruption and next item', 'concurrent wakes make one claim',
               'drained queue reports a native-owner/configuration wait']
    for stage in ('result', 'settlement'):
        directory = root / ('kill-' + stage)
        config2, ids = fixture(directory, ranking, selection, 2)
        interrupt(config2, root / ('checkpoint-' + stage), stage)
        report = command(config2, 'wake')
        require(report['discovery']['verified_results'] == 2 and executions(directory) == ids,
                stage + ' recovery repeated or lost a completed attempt')
        require(all(x not in [b['id'] for b in report['blocked']] for x in ids), stage + ' recovery held success')
        passed.append('restart after ' + stage + ' settles and publishes once')
    active_config, active_ids = fixture(root / 'active-orphan', ranking, selection, 2)
    active_mapping = json.loads((active_config.parent / 'worker.json').read_bytes())
    active_mapping['sleep'] = 30
    write(active_config.parent / 'worker.json', active_mapping)
    interrupt(active_config, root / 'checkpoint-started', 'started')
    active_mapping['sleep'] = 0
    write(active_config.parent / 'worker.json', active_mapping)
    active_report = command(active_config, 'wake')
    require(executions(active_config.parent) == active_ids and active_report['discovery']['verified_results'] == 1
            and any(x['id'] == active_ids[0] and x['attempts'] == 1 for x in active_report['blocked']),
            'live orphan was not fenced and settled once')
    passed.append('live orphan fenced by process identity before next attempt')
    pending_config, pending_ids = fixture(root / 'pending-revision', ranking, selection, 2)
    interrupt(pending_config, root / 'checkpoint-pending-revision', 'result')
    pending_ranking_path = pending_config.parent / 'Ranking.json'
    pending_selection_path = pending_config.parent / 'Selection.json'
    pending_ranking = json.loads(pending_ranking_path.read_bytes())
    pending_ranking['reader_revision'] += '-changed-during-result'
    write(pending_ranking_path, pending_ranking)
    pending_selection = json.loads(pending_selection_path.read_bytes())
    pending_selection['ranking_sha256'] = sha256(pending_ranking_path.read_bytes()).hexdigest()
    write(pending_selection_path, pending_selection)
    pending = command(pending_config, 'wake')
    with sqlite3.connect(pending_config.parent / 'store' / 'ledger.sqlite3') as db:
        state, attempts = db.execute('SELECT state,attempts FROM jobs WHERE id=?', (pending_ids[0],)).fetchone()
    require(state == 'waiting_evidence' and attempts == 1 and pending['discovery']['verified_results'] == 1
            and pending['last_verified_progress']['id'] not in pending_ids,
            'changed reader allowed a pending old result to settle as success')
    passed.append('changed reader holds an interrupted pending result')
    revision_ranking = json.loads((config.parent / 'Ranking.json').read_bytes())
    revision_ranking['reader_revision'] += '-changed'
    write(config.parent / 'Ranking.json', revision_ranking)
    revision_selection = json.loads((config.parent / 'Selection.json').read_bytes())
    revision_selection['ranking_sha256'] = sha256((config.parent / 'Ranking.json').read_bytes()).hexdigest()
    write(config.parent / 'Selection.json', revision_selection)
    changed = command(config, 'status')
    require(changed['discovery']['verified_results'] == 0 and changed['last_verified_progress'] is None,
            'prior reader success survived changed revision')
    changed_first = command(config, 'wake')
    require(changed_first['discovery']['verified_results'] == 1
            and changed_first['last_verified_progress']['id'] not in jobs, 'old ranking was claimed')
    passed.append('changed reader revision excludes prior success and old queued jobs')
    passed += changing_work(root / 'changing', ranking, selection)
    forbidden = json.loads(config.read_bytes())
    forbidden['workers']['executable'] = forbidden['workers']['investigate_reader']
    bad_config = config.parent / 'forbidden.json'
    write(bad_config, forbidden)
    refused = subprocess.run([sys.executable, '-B', str(SCRIPT), '--config', str(bad_config), 'wake'],
                             capture_output=True, text=True, timeout=30)
    require(refused.returncode != 0 and 'offline decisions only' in refused.stderr,
            'capture decision was accepted as an offline worker')
    passed.append('capture workers cannot be configured')
    (config.parent / 'Stop.json').touch()
    stopped = command(config, 'wake')
    require(stopped['status'] == 'stopped' and stopped['wait']['condition'] == 'stop marker exists', 'stop marker ignored')
    passed.append('stop marker prevents admission')
    print(json.dumps({'passed': passed, 'input': {'ranking': str(args.ranking), 'selection': str(args.selection)},
                      'platform': sys.platform, 'native_acceptance': 'not_established'}, indent=2))
    return 0


KILLED_WRITER = '''import sqlite3, sys, time
db = sqlite3.connect(sys.argv[1], isolation_level=None)
db.execute('PRAGMA cache_size=1')
db.execute('BEGIN IMMEDIATE')
db.execute('CREATE TABLE filler (x)')
db.executemany('INSERT INTO filler VALUES (?)', [('y' * 3000,) for _ in range(400)])
print('ready', flush=True)
time.sleep(600)
'''


def changing_work(root, ranking, selection):
    """What happens to finished, held and waiting work when something it depends on changes."""
    config, jobs = fixture(root, ranking, selection, 2)
    (root / 'helper.py').write_text('VERSION = 1\n')
    (root / 'started.py').write_text(f'import sys\nsys.path[:0] = [{str(root)!r}, {str(HERE)!r}]\nimport helper\nfrom CheckGapProgress import worker\nsys.exit(worker(sys.argv[1]))\n')
    cfg = json.loads(config.read_bytes())
    cfg['workers']['investigate_reader'] = [sys.executable, '-B', str(root / 'started.py'), str(root)]
    write(config, cfg)
    ids = lambda: [i['id'] for i in inputs(config)[2] if i['decision'] == 'investigate_reader']
    first = command(config, 'wake')
    require(first['discovery']['verified_results'] == 1, 'fixture attempt failed')
    limit = 3
    for turn in range(1, limit + 1):
        Path(command(config, 'status')['last_verified_progress']['evidence'][0]['path']).write_text('changed')
        again = command(config, 'wake')
        require(len(executions(root)) == turn + 1 and again['discovery']['verified_results'] == 1, 'changed evidence did not lead to one new attempt')
    Path(again['last_verified_progress']['evidence'][0]['path']).write_text('changed')
    for _ in range(2):
        after = command(config, 'wake')
    held = [b for b in after['blocked'] if b['state'] == 'evidence_changed']
    require(len(executions(root)) == limit + 2 and len(held) == 1 and 'inspect what changes it' in held[0]['reason'], 'repeats are not bounded or not explained')
    before = ids()
    mapping = json.loads((root / 'worker.json').read_bytes())
    (root / 'helper.py').write_text('VERSION = 2\n')
    require(not set(ids()) & set(before), 'a changed helper kept the identity of earlier work')
    mapping['fail'] = ids()[:1]
    mapping['sleep'] = 30
    write(root / 'worker.json', mapping)
    command(config, 'wake')
    cfg['timeout_seconds'] = 5
    write(config, cfg)
    slow = command(config, 'wake')
    reasons = ' '.join(b.get('reason', '') for b in slow['blocked'])
    require('"exit_status": 7' in reasons and 'passed its 5 second limit' in reasons, 'held attempts do not say what ended them: ' + reasons)
    # A writer killed in the middle of a change leaves a journal, which the next wake has to roll back.
    ledger = root / 'store/ledger.sqlite3'
    killed = subprocess.Popen([sys.executable, '-c', KILLED_WRITER, str(ledger)], stdout=subprocess.PIPE)
    killed.stdout.readline(); killed.kill(); killed.wait()
    require(Path(str(ledger) + '-journal').is_file(), 'fixture left no journal')
    command(config, 'wake')
    with sqlite3.connect(ledger) as db:
        require(not db.execute("SELECT 1 FROM sqlite_master WHERE name='filler'").fetchone(), 'half of a killed change stayed')
    # A ledger that has seen thousands of earlier rankings must still accept the next one.
    with sqlite3.connect(root / 'store/ledger.sqlite3') as db:
        row = db.execute("SELECT definition,definition_hash FROM jobs WHERE kind LIKE 'gap.%' LIMIT 1").fetchone()
        db.executemany("INSERT INTO jobs(id,kind,definition,definition_hash,state,attempts,created) VALUES (?,'gap.old',?,?,?,?,1)",
                       [(f'gap-old-{i}', row[0], row[1], *(('completed', 1) if i % 2 else ('queued', 0))) for i in range(9990)])
        db.execute("UPDATE settings SET value=(SELECT COUNT(*) FROM jobs) WHERE key='job_count'")
        db.execute("UPDATE settings SET value=(SELECT SUM(length(CAST(definition AS BLOB))) FROM jobs) WHERE key='definition_bytes'")
    kept = set(ids())
    (root / 'helper.py').write_text('VERSION = 3\n')
    write(root / 'worker.json', dict(mapping, fail=[], sleep=0))
    cfg['timeout_seconds'] = 60
    write(config, cfg)
    with sqlite3.connect(root / 'store/ledger.sqlite3') as db:
        db.execute('CREATE TABLE group_solo (job_id TEXT PRIMARY KEY REFERENCES jobs(id))')
        db.execute("INSERT INTO group_solo VALUES ('gap-old-1')")
    require(command(config, 'wake')['discovery']['verified_results'] == 1, 'a full ledger stopped new work')
    with sqlite3.connect(root / 'store/ledger.sqlite3') as db:
        count, stated = db.execute("SELECT COUNT(*),(SELECT value FROM settings WHERE key='job_count') FROM jobs").fetchone()
        size, total = db.execute("SELECT SUM(length(CAST(definition AS BLOB))),(SELECT value FROM settings WHERE key='definition_bytes') FROM jobs").fetchone()
        left = db.execute("SELECT COUNT(*) FROM jobs WHERE id LIKE 'gap-old-%' AND state='queued'").fetchone()[0]
        require(count == stated <= 8000 and size == total and left == 0, 'ledger totals are wrong after old jobs were forgotten')
        require(kept <= {r[0] for r in db.execute('SELECT id FROM jobs')}, 'recent finished jobs were forgotten before older ones')
        require(not db.execute('PRAGMA foreign_key_check').fetchall(), 'forgotten jobs left broken references')
        # Now this finished job is the oldest one and the ledger is full again.
        old = ids()[0]
        db.execute('UPDATE jobs SET created=0 WHERE id=?', (old,))
        db.executemany("INSERT INTO jobs(id,kind,definition,definition_hash,state,attempts,created) VALUES (?,'gap.old',?,?,'completed',1,2)",
                       [(f'gap-more-{i}', row[0], row[1]) for i in range(4500)])
        db.execute("UPDATE settings SET value=(SELECT COUNT(*) FROM jobs) WHERE key='job_count'")
        db.execute("UPDATE settings SET value=(SELECT SUM(length(CAST(definition AS BLOB))) FROM jobs) WHERE key='definition_bytes'")
    runs = executions(root)
    (root / 'helper.py').write_text('VERSION = 4\n')
    command(config, 'wake')
    (root / 'helper.py').write_text('VERSION = 3\n')
    returned = command(config, 'wake')
    require(old in runs and old not in ids() and returned['discovery']['verified_results'] >= 1 and len(set(executions(root))) == len(runs) + 2,
            'a forgotten attempt did not run again under a new identity when its ranking returned')
    with sqlite3.connect(root / 'store/ledger.sqlite3') as db:
        require(db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0] <= 8000 and db.execute("SELECT 1 FROM jobs WHERE id='gap-old-1'").fetchone(),
                'the ledger outgrew its limit or lost a job another record refers to')
    return ['changed evidence leads to a new attempt, at most three times', 'a changed helper script is new work',
            'timeouts and exit codes are named', 'a wake goes on after a writer was killed in the middle of a change', 'a full ledger forgets the oldest finished jobs and goes on']


def windows_arguments():
    # Exercise the actual Windows launcher up to a simulated kernel boundary on Linux.
    import ctypes
    import tempfile
    import types

    class Call:
        def __init__(self, fn=lambda *args: 1):
            self.fn = fn
        def __call__(self, *args):
            return self.fn(*args)

    class Handle:
        def __init__(self, value): self.value = value
        def __int__(self): return self.value
        def Close(self): pass

    class Kernel:
        def __init__(self):
            self.InitializeProcThreadAttributeList = Call(self.initialize)
            self.UpdateProcThreadAttribute = Call(self.attribute)
            self.DeleteProcThreadAttributeList = Call()
            self.CreateProcessW = Call(self.create)
            self.CloseHandle = Call()
            self.attributes = []
        def initialize(self, ptr, count, flags, size):
            ctypes.cast(size, ctypes.POINTER(ctypes.c_size_t))[0] = 128
            return bool(ptr)
        def attribute(self, attrs, flags, kind, data, size, previous, returned):
            self.attributes.append((kind, size))
            return 1
        def create(self, executable, command, unused, unused2, inherit, flags, env, cwd, startup, info):
            from WindowsApi import ProcessInfo, StartupInfoEx
            start = ctypes.cast(startup, ctypes.POINTER(StartupInfoEx)).contents.StartupInfo
            require(start.hStdOutput == start.hStdError, 'shared log handles differ')
            result = ctypes.cast(info, ctypes.POINTER(ProcessInfo)).contents
            result.process, result.thread, result.pid, result.tid = 101, 102, 103, 104
            return 1

    kernel = Kernel()
    ctypes.WinDLL = lambda *args, **kwargs: kernel
    ctypes.get_last_error = lambda: 122
    os.get_handle_inheritable = lambda handle: False
    os.set_handle_inheritable = lambda handle, enabled: None
    def handle(fd):
        os.fstat(fd)
        return fd + 1000
    sys.modules['msvcrt'] = types.SimpleNamespace(get_osfhandle=handle)
    sys.modules['pywintypes'] = types.SimpleNamespace(error=type('PyWinError', (Exception,), {}))
    sys.modules['ApplicationWorkers.WindowsIdentity'] = types.SimpleNamespace(creation_time=lambda h: 'windows:1', process_start=lambda p: 'windows:1')
    sys.modules['WindowsJobMembers'] = types.SimpleNamespace(has_job_members=lambda job: False, observed_members=lambda job: ())
    sys.modules['win32api'] = types.SimpleNamespace(GetLastError=lambda: 0, OpenProcess=lambda *args: Handle(101))
    sys.modules['win32con'] = types.SimpleNamespace(PROCESS_QUERY_LIMITED_INFORMATION=1, SYNCHRONIZE=2)
    sys.modules['win32event'] = types.SimpleNamespace(WAIT_TIMEOUT=258, WAIT_OBJECT_0=0, INFINITE=-1, WaitForSingleObject=lambda *args: 0)
    sys.modules['win32job'] = types.SimpleNamespace(CreateJobObject=lambda *a: Handle(200),
        QueryInformationJobObject=lambda *a: {'BasicLimitInformation': {}},
        SetInformationJobObject=lambda *a: None, IsProcessInJob=lambda *a: True,
        TerminateJobObject=lambda *a: None, OpenJobObject=lambda *a: Handle(200),
        JobObjectExtendedLimitInformation=1, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE=2,
        JOB_OBJECT_TERMINATE=4, JOB_OBJECT_QUERY=8)
    sys.modules['win32process'] = types.SimpleNamespace(ResumeThread=lambda h: 1,
        GetExitCodeProcess=lambda h: 0, GetProcessMemoryInfo=lambda h: {'PeakWorkingSetSize': 1024},
        TerminateProcess=lambda *a: None)
    sys.path.insert(0, str(HERE.parents[2]))
    import Processes
    Processes.sys = types.SimpleNamespace(platform='win32')
    with tempfile.TemporaryDirectory() as tmp, open(Path(tmp) / 'log', 'ab') as log:
        process, gate = Processes.start_process([sys.executable, '-c', 'pass'], tmp, dict(os.environ), log, log)
        require(gate is None and process.pid == 103, 'Windows launch preparation failed')
        process.resume()
        require(Processes.finish_process(process)['exit_status'] == 0, 'Windows completion failed')
        require(Processes.stop_orphan(process.pid, 'windows:1', 0, process.job_name), 'Windows orphan termination failed')
        job_api = sys.modules['win32job']
        event_api = sys.modules['win32event']
        original_open, original_wait = job_api.OpenJobObject, event_api.WaitForSingleObject
        def missing_job(*args):
            error = sys.modules['pywintypes'].error('job not found')
            error.winerror = 2
            raise error
        try:
            job_api.OpenJobObject = missing_job
            require(Processes.stop_orphan(process.pid, 'windows:1', 0, process.job_name), 'exited orphan was not recognized')
            event_api.WaitForSingleObject = lambda *args: event_api.WAIT_TIMEOUT
            try:
                Processes.stop_orphan(process.pid, 'windows:1', 0, process.job_name)
            except OSError as error:
                require('remained live' in str(error), 'missing live orphan refusal')
            else:
                raise ValueError('live orphan without job was accepted')
        finally:
            job_api.OpenJobObject, event_api.WaitForSingleObject = original_open, original_wait
        process.close()
    require([kind for kind, size in kernel.attributes] == [0x20002, 0x2000D], 'inherited handles or job missing')
    from GapProgress import atomic, job_directory, read
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        first = 'gap-' + 'a' * 64
        other = 'gap-' + 'a' * 20 + 'b' * 44
        short = job_directory(root, first, create=True)
        require(job_directory(root, first) == short, 'short job directory not found')
        try:
            job_directory(root, other, create=True)
        except ValueError:
            pass
        else:
            raise ValueError('colliding job prefix was accepted')
        legacy_job = 'gap-' + 'c' * 64
        (root / legacy_job).mkdir()
        require(job_directory(root, legacy_job) == root / legacy_job, 'legacy job directory not found')
        real_replace = os.replace
        calls = []
        def locked(source, target):
            calls.append(1)
            if len(calls) < 3:
                error = PermissionError('sharing violation')
                error.winerror = 32
                raise error
            return real_replace(source, target)
        try:
            os.replace = locked
            atomic(root / 'status.json', {'ok': True})
            require(len(calls) == 3 and read(root / 'status.json') == {'ok': True}, 'locked status did not retry')
            def always_locked(source, target):
                error = PermissionError('sharing violation')
                error.winerror = 32
                raise error
            os.replace = always_locked
            try:
                atomic(root / 'status.json', {'ok': False})
            except OSError as error:
                require('remained locked after 10 attempts' in str(error), 'missing final lock error')
            else:
                raise ValueError('persistent lock was hidden')
            def denied(source, target):
                raise PermissionError('access denied')
            os.replace = denied
            try:
                atomic(root / 'status.json', {'ok': False})
            except PermissionError:
                pass
            else:
                raise ValueError('permission denial was hidden')
        finally:
            os.replace = real_replace
    print(json.dumps({'passed': ['real Windows argument preparation and job attributes at stubbed kernel boundary',
                                  'short directory identity collision and legacy lookup',
                                  'locked status retry and permission refusal'], 'platform': sys.platform}))


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1] == '--windows-argument-check':
        windows_arguments()
        sys.exit(0)
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        sys.exit(worker(sys.argv[2]))
    sys.exit(main())
