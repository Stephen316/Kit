import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time


# independent processes must exercise the actual controller transaction boundary
def command(root, store, *args):
    return [sys.executable, str(root / 're/automation/Controller.py'), '--store', str(store), *map(str, args)]


# retained subprocess diagnostics make swallowed sqlite failures independently inspectable
def invoke(root, store, *args):
    started = time.monotonic()
    result = subprocess.run(command(root, store, *args), capture_output=True, text=True, encoding='utf-8', timeout=115)
    return {'code': result.returncode, 'stderr': result.stderr, 'stdout': result.stdout, 'seconds': time.monotonic() - started}


# a held writer must not discard concurrent claims or duplicate attempt accounting
def run(root, directory, seconds, expected):
    directory.mkdir(parents=True, exist_ok=False)
    store = directory / 'Store'
    assert invoke(root, store, 'init', '--max-running', 64)['code'] == 0
    jobs = [{'id': f'contention:{i}', 'kind': 'fixture.inspect', 'inputs': {}, 'rule_version': 'rule@1', 'tool_version': 'tool@1', 'lease_seconds': 120, 'timeout_seconds': 300} for i in range(24)]
    batch = directory / 'Jobs.json'
    batch.write_text(json.dumps({'jobs': jobs}), encoding='utf-8')
    assert invoke(root, store, 'submit-batch', batch)['code'] == 0
    result_path = directory / 'Result.json'
    result_path.write_text('{"fixture":true}', encoding='utf-8')
    with sqlite3.connect(store / 'ledger.sqlite3', isolation_level=None) as blocker:
        blocker.execute('BEGIN IMMEDIATE')
        with ThreadPoolExecutor(max_workers=16) as pool:
            futures = [pool.submit(invoke, root, store, 'claim', '--worker', f'worker:{i}', '--claim-file', directory / f'Lease{i}.json') for i in range(16)]
            time.sleep(seconds)
            blocker.execute('ROLLBACK')
            claims = [future.result() for future in futures]
    blocker.close()
    (directory / 'Claims.json').write_text(json.dumps(claims, indent=2), encoding='utf-8')
    if expected == 'failure':
        assert any(item['code'] != 0 and 'OperationalError' in item['stderr'] for item in claims), claims
    else:
        assert all(item['code'] == 0 for item in claims), claims
        with ThreadPoolExecutor(max_workers=16) as pool:
            futures = [pool.submit(invoke, root, store, 'finish', '--lease', directory / f'Lease{i}.json', '--outcome', 'completed', '--result', result_path, '--reason', 'contention process fixture') for i in range(16)]
            finishes = [future.result() for future in futures]
        assert all(item['code'] == 0 for item in finishes), finishes
        with sqlite3.connect(store / 'ledger.sqlite3') as database:
            completed = database.execute("SELECT COUNT(*) FROM jobs WHERE state='completed'").fetchone()[0]
            attempts = database.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]
            assert (completed, attempts) == (16, 16), (completed, attempts)
        database.close()
        (directory / 'Finishes.json').write_text(json.dumps(finishes, indent=2), encoding='utf-8')
    report = {'root_revision': subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip(), 'held_writer_seconds': seconds, 'requests': len(claims), 'failed': sum(item['code'] != 0 for item in claims), 'expectation': expected, 'passed': True}
    (directory / 'Report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)


# a busy commit must retain its transaction rather than publish the event twice
def commit_child(root, directory):
    sys.path.insert(0, str(root / 're/automation'))
    from Ledger import Ledger
    with Ledger(directory / 'Store') as ledger:
        ledger.event(None, 'contention_commit_probe', {'once': True})
        (directory / 'Ready').touch()
        until = time.monotonic() + 100
        while not (directory / 'Commit').exists():
            if time.monotonic() > until:
                raise TimeoutError('commit peer was not released')
            time.sleep(.02)


# an independent reader must delay a genuine ledger commit without losing its mutation
def check_commit(root, directory, seconds):
    directory.mkdir(parents=True, exist_ok=False)
    store = directory / 'Store'
    assert invoke(root, store, 'init')['code'] == 0
    child = subprocess.Popen([sys.executable, __file__, '--root', str(root), '--directory', str(directory), '--commit-child'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        until = time.monotonic() + 30
        while not (directory / 'Ready').exists():
            if child.poll() is not None or time.monotonic() > until:
                raise RuntimeError('commit child did not reach transaction')
            time.sleep(.02)
        with sqlite3.connect(store / 'ledger.sqlite3', isolation_level=None) as reader:
            reader.execute('BEGIN')
            reader.execute('SELECT COUNT(*) FROM events').fetchone()
            (directory / 'Commit').touch()
            time.sleep(seconds)
            assert child.poll() is None
            reader.execute('ROLLBACK')
        reader.close()
        stdout, stderr = child.communicate(timeout=110)
        assert child.returncode == 0, stderr
        assert 'controller_sqlite_busy' in stderr and 'COMMIT' in stderr, stderr
        with sqlite3.connect(store / 'ledger.sqlite3') as database:
            assert database.execute("SELECT COUNT(*) FROM events WHERE action='contention_commit_probe'").fetchone()[0] == 1
        database.close()
        report = {'passed': True, 'held_reader_seconds': seconds, 'event_count': 1, 'stderr': stderr}
        (directory / 'Report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps(report), flush=True)
    finally:
        if child.poll() is None:
            child.terminate()
            child.communicate(timeout=15)


# lease servicing and settlement must survive the same lock in the real supervisor
def check_supervisor(root, directory, seconds):
    sys.path[:0] = [str(root), str(root / 're/automation')]
    from tests.Research.SupervisorClient import SessionHost, FixtureJob
    directory.mkdir(parents=True, exist_ok=False)
    host = SessionHost(directory, {'authoring': 1, 'inference': 8}, {'fixture.capture': 'authoring', 'fixture.decode': 'inference'})
    registry_path = directory / 'Runners.json'
    registry = json.loads(registry_path.read_text(encoding='utf-8'))
    for entry in registry['runners'].values():
        entry.update(argv=[sys.executable, str(root / 're/automation/Investigator/WeightedPeer.py'), '{session}'], initial_peak_memory_mib=32, max_memory_mib=256)
    registry_path.write_text(json.dumps(registry), encoding='utf-8')
    jobs = [FixtureJob('healthy-native', 'fixture.capture', lease_seconds=60, timeout_seconds=180, max_attempts=1, options={'hold_seconds': seconds + 8})]
    jobs += [FixtureJob(f'fast:{i}', 'fixture.decode', lease_seconds=60, timeout_seconds=180, max_attempts=1, options={'hold_seconds': .1}) for i in range(24)]
    host.SubmitJobs(jobs)
    with open(directory / 'Supervisor.jsonl', 'w', encoding='utf-8') as output, open(directory / 'Supervisor.stderr', 'w', encoding='utf-8') as errors:
        child = subprocess.Popen(host.Command + ['run', '--idle-seconds', '2', '--max-seconds', '180'], env=host.Environment, stdout=output, stderr=errors)
        try:
            host.WaitSession('healthy-native', Timeout=40)
            with sqlite3.connect(host.StorePath / 'ledger.sqlite3', timeout=30, isolation_level=None) as blocker:
                blocker.execute('BEGIN IMMEDIATE')
                time.sleep(seconds)
                assert child.poll() is None
                blocker.execute('ROLLBACK')
            blocker.close()
            child.wait(timeout=210)
            assert child.returncode == 0
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=20)
    events = [json.loads(line) for line in (directory / 'Supervisor.jsonl').read_text(encoding='utf-8').splitlines()]
    finished = [event for event in events if event.get('event') == 'finished']
    assert len(finished) == 25 and all(event['outcome'] == 'completed' and event['attempt'] == 1 for event in finished), finished
    assert not any(event.get('event') in ('renew_error', 'claim_transport_failed') for event in events)
    errors = (directory / 'Supervisor.stderr').read_text(encoding='utf-8')
    assert 'controller_sqlite_busy' in errors, errors
    report = {'passed': True, 'held_writer_seconds': seconds, 'lease_seconds': 60, 'completed_once': len(finished), 'supervisor_exit': child.returncode, 'cad_launches': 0, 'model_calls': 0}
    (directory / 'Report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)


# damaged stores must retain their real sqlite diagnosis without a contention retry
def check_invalid(root, directory):
    directory.mkdir(parents=True, exist_ok=False)
    store = directory / 'Store'
    store.mkdir()
    (store / 'ledger.sqlite3').write_bytes(b'independently authored invalid database')
    result = invoke(root, store, 'status')
    assert result['code'] == 1, result
    error = json.loads(result['stderr'])
    assert error['message'] == 'file is not a database' and error['sqlite_errorcode'] == sqlite3.SQLITE_NOTADB, result
    assert 'controller_sqlite_busy' not in result['stderr'], result
    (directory / 'Report.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'passed': True, 'sqlite_errorcode': error['sqlite_errorcode']}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--seconds', type=float, default=33)
    parser.add_argument('--expect', choices=['failure', 'success'], default='success')
    parser.add_argument('--commit-child', action='store_true')
    parser.add_argument('--commit', action='store_true')
    parser.add_argument('--supervisor', action='store_true')
    parser.add_argument('--invalid', action='store_true')
    args = parser.parse_args()
    if args.commit_child:
        commit_child(args.root.resolve(), args.directory.resolve())
    elif args.commit:
        check_commit(args.root.resolve(), args.directory.resolve(), args.seconds)
    elif args.supervisor:
        check_supervisor(args.root.resolve(), args.directory.resolve(), args.seconds)
    elif args.invalid:
        check_invalid(args.root.resolve(), args.directory.resolve())
    else:
        run(args.root.resolve(), args.directory.resolve(), args.seconds, args.expect)
