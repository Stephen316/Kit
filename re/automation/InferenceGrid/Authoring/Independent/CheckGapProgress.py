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
    mapping = json.loads(Path(mapping_path).read_bytes())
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
              'workers': {'investigate_reader': [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', str(root / 'worker.json')]}}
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


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        sys.exit(worker(sys.argv[2]))
    sys.exit(main())
