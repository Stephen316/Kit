# SPDX-License-Identifier: MIT
"""Exercise supervisor gap wakes with real processes and synthetic offline work."""
import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
AUTHOR = HERE.parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(HERE))
from CheckGapProgress import fixture, write


def require(condition, message):
    if not condition:
        raise ValueError(message)


def wait_for(fn, message, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = fn()
        if result:
            return result
        time.sleep(.05)
    raise ValueError(message)


def read(path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError):
        return {}


def held_worker(mapping_path):
    mapping = read(Path(mapping_path))
    job = os.environ['GAP_JOB']
    with Path(mapping['log']).open('a', encoding='utf-8') as stream:
        stream.write(job + '\n')
    while Path(mapping['hold']).exists():
        time.sleep(.05)
    evidence = Path(os.environ['GAP_RESULT']).with_name('evidence.txt')
    evidence.write_text('offline fixture evidence for ' + job, encoding='utf-8')
    write(os.environ['GAP_RESULT'], {'job': job, 'outcome': 'completed', 'reason': 'fixture evidence recorded',
          'evidence': [{'path': str(evidence), 'sha256': sha256(evidence.read_bytes()).hexdigest()}]})


def launch(script, config):
    return subprocess.Popen([sys.executable, '-B', str(Path(__file__).resolve()), '--serve', str(script), str(config)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def stop(process, guard):
    (guard / 'Stop.json').touch()
    out, err = process.communicate(timeout=20)
    require(process.returncode == 0, 'supervisor failed: ' + err[-2000:] + out[-1000:])


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ranking', type=Path, required=True)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--base-revision', required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    ranking, selection = read(args.ranking), read(args.selection)
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    current = AUTHOR / 'SuperviseResearch.py'
    baseline = root / 'Baseline.py'
    baseline.write_bytes(subprocess.check_output(['git', '-C', str(ROOT), 'show',
                                                 args.base_revision + ':re/automation/InferenceGrid/Authoring/SuperviseResearch.py']))

    def setup(name, gap=True):
        directory = root / name
        directory.mkdir()
        guard, output = directory / 'guard', directory / 'output'
        guard.mkdir(); output.mkdir()
        status = {'status': 'settled', 'pending_capture_batches': 0,
                  'reason': 'no eligible progress-qualified successor cohort'}
        write(guard / 'Status.json', status)
        settings = {'revision': revision, 'output': str(output),
                    'snapshot': sha256((guard / 'Status.json').read_bytes()).hexdigest(), 'workers': {}}
        config = guard / 'SupervisorConfig.json'
        gap_path = None
        if gap:
            gap_path, jobs = fixture(directory / 'gap', ranking, selection, 2)
            policy = read(gap_path)
            policy['stop_marker'] = str(guard / 'Stop.json')
            write(gap_path, policy)
            settings['gap_progress'] = {'config': str(gap_path), 'sha256': sha256(gap_path.read_bytes()).hexdigest()}
        else:
            jobs = []
        write(config, settings)
        return guard, output, config, gap_path, jobs

    def status(output):
        return read(output / 'Supervisor.json')

    passed = []
    guard, output, config, _, _ = setup('absent', False)
    before = launch(baseline, config)
    out, err = before.communicate(timeout=15)
    require(before.returncode == 0, 'baseline failed: ' + err + out)
    old = status(output)
    after = launch(current, config)
    out, err = after.communicate(timeout=15)
    require(after.returncode == 0, 'option-absent supervisor failed: ' + err + out)
    new = status(output)
    for value in (old, new):
        value.pop('pid'); value.pop('updated')
    require(old == new, 'option-absent status differs from baseline')
    passed.append('option absent matches baseline status (except pid and time)')

    guard, output, config, gap, jobs = setup('sequence')
    process = launch(current, config)
    try:
        result = wait_for(lambda: status(output).get('workers', {}).get('gap_progress', {}).get('state') == 'waiting'
                          and read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == 2,
                          'two items did not progress to waiting')
        worker = status(output)['workers']['gap_progress']
        require(worker['exit'] == 0 and worker['gap_progress_sha256'] == sha256((gap.parent / 'store/GapProgress.json').read_bytes()).hexdigest()
                and worker['wait'], 'missing exit, report hash or wait')
        attempts = (output / 'Attempts.json').read_bytes()
        log = (output / 'GapProgress.log').read_bytes()
        time.sleep(1.5)
        require((output / 'Attempts.json').read_bytes() == attempts and (output / 'GapProgress.log').read_bytes() == log,
                'drained wait repeatedly woke')
        require(len((gap.parent / 'executions.txt').read_text().splitlines()) == 2, 'unexpected worker executions')
        passed.append('two items completed; waiting report stable without repeated wakes')
        evidence = Path(read(gap.parent / 'store/GapProgress.json')['last_verified_progress']['evidence'][0]['path'])
        original = evidence.read_bytes()
        stat = evidence.stat()
        evidence.write_bytes(b'x' * len(original))
        os.utime(evidence, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        wait_for(lambda: read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == 1,
                 'same-size same-mtime changed evidence remained verified')
        require((output / 'GapProgress.log').read_bytes() == log, 'recheck relaunched work')
        evidence.write_bytes(original)
        wait_for(lambda: read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == 2,
                 'restored evidence was not reverified')
        evidence.unlink()
        wait_for(lambda: read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == 1,
                 'removed evidence remained verified')
        evidence.write_bytes(original)
        wait_for(lambda: read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == 2,
                 'restored removed evidence was not reverified')
        require(len((gap.parent / 'executions.txt').read_text().splitlines()) == 2, 'evidence recheck repeated work')
        passed.append('changed, removed and restored evidence reverified without worker relaunch')
        changed = read(gap.parent / 'Ranking.json')
        changed['reader_revision'] += '-new'
        write(gap.parent / 'Ranking.json', changed)
        selection2 = read(gap.parent / 'Selection.json')
        selection2['ranking_sha256'] = sha256((gap.parent / 'Ranking.json').read_bytes()).hexdigest()
        write(gap.parent / 'Selection.json', selection2)
        wait_for(lambda: len((gap.parent / 'executions.txt').read_text().splitlines()) >= 4,
                 'changed ranking and selection did not wake')
        passed.append('changed ranking and selection trigger another wake')
        stop(process, guard)
        require(status(output).get('status') == 'stopped', 'stop marker not published')
        passed.append('stop marker stops supervisor')
    finally:
        if process.poll() is None:
            stop(process, guard)

    guard, output, config, gap, jobs = setup('interrupted')
    mapping_path = gap.parent / 'worker.json'
    mapping = read(mapping_path); mapping['sleep'] = 30; write(mapping_path, mapping)
    process = launch(current, config)
    try:
        worker = wait_for(lambda: (status(output).get('workers', {}).get('gap_progress', {})
                                   if (gap.parent / 'executions.txt').exists() else None), 'worker did not start')
        pid = worker['pid']
        mapping['sleep'] = 0; write(mapping_path, mapping)
        if sys.platform == 'win32':
            import win32api, win32con, win32process
            handle = win32api.OpenProcess(win32con.PROCESS_TERMINATE, False, pid)
            try:
                win32process.TerminateProcess(handle, 1)
            finally:
                handle.Close()
        else:
            os.kill(pid, signal.SIGKILL)
        wait_for(lambda: read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == 1
                 and status(output).get('workers', {}).get('gap_progress', {}).get('state') == 'waiting',
                 'interrupted child was not recovered')
        report = read(gap.parent / 'store/GapProgress.json')
        require(any(row['id'] == jobs[0] and row['attempts'] == 1 and 'interrupted' in row.get('reason', '')
                    for row in report['blocked']), 'interrupted item was not held')
        require(len((gap.parent / 'executions.txt').read_text().splitlines()) == 2, 'interrupted item repeated')
        passed.append('killed gap child recovered, orphan fenced, interrupted item held and next item completed')
        stop(process, guard)
    finally:
        if process.poll() is None:
            stop(process, guard)

    guard, output, config, gap, _ = setup('restart-owner')
    mapping_path = gap.parent / 'worker.json'
    hold = gap.parent / 'hold'; hold.touch()
    mapping = read(mapping_path); mapping['hold'] = str(hold); write(mapping_path, mapping)
    policy = read(gap)
    policy['workers']['investigate_reader'] = [sys.executable, '-B', str(Path(__file__).resolve()), '--hold-worker', str(mapping_path)]
    write(gap, policy)
    settings = read(config); settings['gap_progress']['sha256'] = sha256(gap.read_bytes()).hexdigest(); write(config, settings)
    process = launch(current, config)
    replacement = None
    try:
        child = wait_for(lambda: (status(output).get('workers', {}).get('gap_progress', {})
                                  if (gap.parent / 'executions.txt').exists() else None), 'restart child missing')
        pid = child['pid']
        process.kill(); process.communicate(timeout=10)
        replacement = launch(current, config)
        if sys.platform != 'win32':
            wait_for(lambda: status(output).get('pid') == replacement.pid
                     and status(output).get('workers', {}).get('gap_progress', {}).get('pid') == pid,
                     'replacement did not track the live gap identity')
        hold.unlink()
        expected = 1 if sys.platform == 'win32' else 2
        wait_for(lambda: read(gap.parent / 'store/GapProgress.json').get('discovery', {}).get('verified_results') == expected
                 and status(output).get('workers', {}).get('gap_progress', {}).get('state') == 'waiting',
                 'replacement did not finish the remaining work')
        require(len((gap.parent / 'executions.txt').read_text().splitlines()) == 2, 'restart duplicated work')
        stop(replacement, guard)
        passed.append('replacement supervisor recovers without duplicate work')
    finally:
        if process.poll() is None:
            stop(process, guard)
        if replacement is not None and replacement.poll() is None:
            stop(replacement, guard)

    guard, output, config, gap, _ = setup('stop-active')
    mapping_path = gap.parent / 'worker.json'
    mapping = read(mapping_path); mapping['sleep'] = 30; write(mapping_path, mapping)
    process = launch(current, config)
    try:
        child = wait_for(lambda: (status(output).get('workers', {}).get('gap_progress', {})
                                  if (gap.parent / 'executions.txt').exists() else None), 'active gap child missing')
        pid = child['pid']
        with sqlite3.connect(gap.parent / 'store/ledger.sqlite3') as db:
            worker_pid, worker_start = db.execute("SELECT pid,process_start FROM gap_sessions WHERE owner_pid=?", (pid,)).fetchone()
        require(worker_pid and worker_start, 'active worker identity was not published')
        stop(process, guard)
        require(status(output).get('status') == 'stopped', 'active stop not published')
        sys.path.insert(0, str(ROOT / 're/automation'))
        from Processes import process_start
        require(process_start(pid, live=True) is None, 'gap child survived stop')
        require(process_start(worker_pid, live=True) != worker_start, 'gap worker survived stop')
        passed.append('stop marker stops active gap child and its identified worker')
    finally:
        if process.poll() is None:
            stop(process, guard)

    guard, output, config, gap, _ = setup('hash-refusal')
    fixture_root = root / 'ordinary-worker'
    script = fixture_root / 're/automation/InferenceGrid/Authoring/Fixture.py'
    script.parent.mkdir(parents=True)
    script.write_text('import time\ntime.sleep(60)\n', encoding='utf-8')
    git_env = dict(os.environ, GIT_AUTHOR_NAME='Fixture', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                   GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid')
    for command in (['git', 'init', '-q', str(fixture_root)],
                    ['git', '-C', str(fixture_root), 'add', 're/automation'],
                    ['git', '-C', str(fixture_root), 'commit', '-qm', 'fixture']):
        subprocess.run(command, check=True, env=git_env)
    fixture_revision = subprocess.check_output(['git', '-C', str(fixture_root), 'rev-parse', 'HEAD'], text=True).strip()
    fixture_config = guard / 'FixtureSettings.json'
    write(fixture_config, {})
    receipts = root / 'ordinary-receipts'; receipts.mkdir()
    settings = read(config)
    settings['workers']['fixture'] = {'root': str(fixture_root), 'revision': fixture_revision,
        'script': 'Fixture.py', 'config': fixture_config.name, 'config_sha256': sha256(fixture_config.read_bytes()).hexdigest(),
        'progress': str(root / 'ordinary-progress.json'), 'lock': str(root / 'ordinary-lock.sqlite3'), 'receipts': str(receipts)}
    write(config, settings)
    process = launch(current, config)
    fixture_pid = None
    fixture_start = None
    try:
        wait_for(lambda: status(output).get('workers', {}).get('gap_progress', {}).get('state') == 'waiting'
                 and status(output).get('workers', {}).get('fixture', {}).get('state') == 'running',
                 'gap or ordinary worker did not reach its expected state')
        fixture_pid = status(output)['workers']['fixture']['pid']
        sys.path.insert(0, str(ROOT / 're/automation'))
        from Processes import process_start
        fixture_start = process_start(fixture_pid, live=True)
        require(fixture_start, 'ordinary worker identity unavailable')
        ranking_path = gap.parent / 'Ranking.json'
        ranking_path.write_bytes(ranking_path.read_bytes() + b' ')
        wait_for(lambda: read(output / 'Attempts.json').get('gap_progress', {}).get('recoveries') == 1
                 and read(output / 'Attempts.json').get('gap_progress', {}).get('finished') is True,
                 'failed gap child was not reconciled once')
        require(status(output).get('workers', {}).get('gap_progress', {}).get('exit') == 1,
                'failed gap child exit was not recorded')
        log = (output / 'GapProgress.log').read_bytes()
        time.sleep(1.5)
        require((output / 'GapProgress.log').read_bytes() == log, 'unchanged failure repeatedly woke')
        require(status(output)['workers']['fixture']['state'] == 'running', 'gap failure stopped ordinary worker')
        passed.append('failed gap child reconciled once without busy loop; ordinary worker kept running')
        gap.write_bytes(gap.read_bytes() + b' ')
        wait_for(lambda: 'gap settings changed' in status(output).get('workers', {}).get('gap_progress', {}).get('detail', ''),
                 'changed config hash was not refused')
        refused = status(output)['workers']['gap_progress']
        require(refused['exit'] == 1 and refused['gap_progress_sha256'] and refused['wait'],
                'pin refusal omitted previous exit, report hash or wait')
        require(status(output)['workers']['fixture']['state'] == 'running', 'pin refusal stopped ordinary worker')
        passed.append('changed gap configuration hash refused; ordinary worker kept running')
        stop(process, guard)
    finally:
        if process.poll() is None:
            stop(process, guard)
        if fixture_pid and process_start(fixture_pid, live=True) == fixture_start:
            try:
                os.kill(fixture_pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    print(json.dumps({'result': 'PASS', 'passed': passed, 'platform': sys.platform, 'revision': revision,
                      'native_acceptance': 'not_established'}, indent=2))


def serve(script, config):
    sys.path.insert(0, str(AUTHOR))
    spec = importlib.util.spec_from_file_location('supervisor_under_check', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    original_sleep = time.sleep
    module.time.sleep = lambda seconds: original_sleep(min(seconds, .1))
    module.GAP_RECHECK_SECONDS = .5
    module.Supervise(Path(config))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--hold-worker':
        held_worker(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == '--serve':
        serve(sys.argv[2], sys.argv[3])
    else:
        try:
            run()
        except Exception as error:
            import traceback
            traceback.print_exc()
            print(json.dumps({'result': 'FAIL', 'error': str(error)}), file=sys.stderr)
            sys.exit(1)
