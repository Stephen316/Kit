# SPDX-License-Identifier: MIT
"""Read real gap stores with the plain progress report while idle, half written and busy, and check that none of their files change."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
AUTHOR = HERE.parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
import GapIntake
from GapProgress import RULE, worker_pins
from CheckGapProgress import write
from CheckGapSupervision import launch, read, require, stop, wait_for
from Records import digest

P04 = ROOT / 're/automation/PairedCaptures/P04/solidworks-c1986308375a'
P03 = ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT'
STATUS = HERE / 'PipelineStatus.py'
# Picked from the fixture ranking by decision, so the store holds every kind of open gap.
PICKS = (('investigate_reader', 4), ('identify_class', 2), ('incomplete_controls', 1), ('reserved_evidence', 3), ('deferred', 2))
CAPTURES = ('extrude-midplane', 'shell')
INTERNAL = ('waiting_owner', 'waiting_configuration', 'waiting_evidence', 'evidence_changed', 'waiting_application', 'offline_rule')

KILLED_WRITER = '''import sqlite3, sys, time
db = sqlite3.connect(sys.argv[1], isolation_level=None)
db.execute('PRAGMA cache_size=1')
db.execute('BEGIN IMMEDIATE')
db.execute('CREATE TABLE filler (x)')
db.executemany('INSERT INTO filler VALUES (?)', [('y' * 3000,) for _ in range(400)])
print('ready', flush=True)
time.sleep(600)
'''
BUSY_WRITER = '''import json, sqlite3, sys, time
db = sqlite3.connect(sys.argv[1], isolation_level=None, timeout=0)
db.execute('CREATE TABLE IF NOT EXISTS busy_writer (n INTEGER)')
db.execute('INSERT INTO busy_writer VALUES (0)')
commits = busy = 0
end = time.monotonic() + float(sys.argv[2])
while time.monotonic() < end:
    try:
        db.execute('BEGIN IMMEDIATE')
        db.execute('UPDATE busy_writer SET n=n+1')
        db.execute('COMMIT')
        commits += 1
        time.sleep(.01)
    except sqlite3.OperationalError:
        busy += 1
        if db.in_transaction:
            db.execute('ROLLBACK')
print(json.dumps({'commits': commits, 'busy': busy}))
'''
OLD_SUPERVISOR = '''import json, os, sqlite3, sys, time
from pathlib import Path
output = Path(sys.argv[1])
db = sqlite3.connect(output / 'Supervisor.sqlite3', timeout=0)
db.execute('BEGIN EXCLUSIVE')
(output / 'Supervisor.json').write_text(json.dumps({'pid': os.getpid(), 'status': 'running', 'updated': time.time() - 3600, 'workers': {}}), encoding='utf-8')
print('ready', flush=True)
time.sleep(600)
'''


def worker(folder):
    """A stand-in offline worker: it records evidence, or fails for the gaps it is told to fail."""
    mapping = json.loads((Path(folder) / 'worker.json').read_bytes())
    decisions = json.loads(Path(os.environ['GAP_SELECTION']).read_bytes())['decisions']
    if decisions[int(os.environ['GAP_INDEX'])]['gap'] in mapping['fail']:
        return 7
    time.sleep(mapping.get('sleep', 0))
    path = Path(os.environ['GAP_RESULT']).with_name('evidence.txt')
    path.write_text('stand-in evidence for ' + os.environ['GAP_JOB'], encoding='utf-8')
    write(os.environ['GAP_RESULT'], {'job': os.environ['GAP_JOB'], 'outcome': 'completed', 'reason': 'stand-in evidence recorded',
                                     'evidence': [{'path': str(path), 'sha256': sha256(path.read_bytes()).hexdigest()}]})
    return 0


def picks(selection, extra=0):
    decisions = selection['decisions']
    chosen = []
    for kind, count in PICKS:
        found = [i for i, row in enumerate(decisions) if row['decision'] == kind]
        chosen += found[:count + (extra if kind == 'investigate_reader' else 0)]
    chosen += [next(i for i, row in enumerate(decisions) if row['decision'] == 'executable' and row.get('recipe') == recipe) for recipe in CAPTURES]
    return sorted(chosen)


def seed(intake, ranking, selection, chosen, unusable, reader_revision):
    """Stand in for the reader and ranking: a batch for the folder as it is now, built from the fixture ranking."""
    folder, state = GapIntake.settings(intake)
    now = GapIntake.survey(intake)
    batch = state / 'Batches' / now['key']
    batch.mkdir(parents=True)
    named = {pin: name for name, pin in now['files'].items()}
    subset = dict(ranking, reader_revision=reader_revision, ranked=[ranking['ranked'][i] for i in chosen],
                  parts={pin: {'paths': [str(folder / name)]} for pin, name in named.items() if name not in unusable},
                  unavailable={now['files'][name]: why for name, why in unusable.items()})
    write(batch / 'Ranking.json', subset)
    write(batch / 'Selection.json', dict(selection, decisions=[selection['decisions'][i] for i in chosen], batches={}, experiments={},
                                         ranking_sha256=sha256((batch / 'Ranking.json').read_bytes()).hexdigest()))
    return batch


def gap(config, command='wake'):
    run = subprocess.run([sys.executable, '-B', str(HERE / 'GapProgress.py'), '--config', str(config), command],
                         capture_output=True, text=True, encoding='utf-8', timeout=300)
    require(run.returncode == 0, command + ' failed: ' + run.stderr[-1500:])
    return json.loads(run.stdout)


def drain(config):
    for _ in range(40):
        report = gap(config)
        if report['status'] != 'ready' and not report['running'] and not report['next_action']:
            return report
    raise ValueError('the queue did not drain')


def status(config, *extra, codes=(0, 3)):
    run = subprocess.run([sys.executable, '-B', str(STATUS), '--config', str(config), *extra],
                         capture_output=True, text=True, encoding='utf-8', timeout=300)
    require(run.returncode in codes, f'report exited {run.returncode}: ' + run.stderr[-1500:] + run.stdout[-500:])
    return run


def facts(config, *extra):
    run = status(config, '--json', *extra)
    return json.loads(run.stdout)['report'], run.stdout


def tree(*roots):
    """Content, size and modification time of every file and folder under the given roots."""
    found = {}
    for root in roots:
        if not root.exists():
            found[str(root)] = None
            continue
        for path in sorted([root, *root.rglob('*')]):
            info = path.lstat()
            found[str(path)] = ((info.st_mtime_ns,) if path.is_dir() else
                                (info.st_size, info.st_mtime_ns, sha256(path.read_bytes()).hexdigest()))
    return found


def unchanged(roots, action):
    before = tree(*roots)
    result = action()
    after = tree(*roots)
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    require(not changed, 'reading changed files: ' + json.dumps(changed[:10]))
    return result


def recount(config, store, scratch):
    """Count the store again from its database and the batch files, without the report's code."""
    cfg = json.loads(config.read_bytes())
    state = Path(cfg['intake']['state'])
    batch = state / 'Batches' / json.loads((state / 'Current.json').read_bytes())['batch']
    selection = json.loads((batch / 'Selection.json').read_bytes())
    pin = digest({'ranking': sha256((batch / 'Ranking.json').read_bytes()).hexdigest(),
                  'selection': sha256((batch / 'Selection.json').read_bytes()).hexdigest()})
    shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir()
    for name in ('ledger.sqlite3', 'ledger.sqlite3-journal'):
        if (store / name).is_file():
            shutil.copyfile(store / name, scratch / name)
    pins = worker_pins(cfg)
    with sqlite3.connect(scratch / 'ledger.sqlite3') as db:
        rows = db.execute('SELECT id, decision, identity FROM gap_items WHERE snapshot=?', (pin,)).fetchall()
        jobs = dict(db.execute('SELECT id, state FROM jobs'))
        results = dict(db.execute('SELECT job, result FROM gap_sessions'))
    current = {}
    for job, decision, identity in rows:
        identity = json.loads(identity)
        wanted = pins.get((RULE, identity.get('rule_key') or identity['recipe'])) if decision == RULE else pins.get(decision)
        if identity['worker'] != wanted:
            continue
        key = (identity['gap'], identity['phase'])
        if key not in current or (identity.get('rerun') or 0) > current[key][2]:
            current[key] = (job, decision, identity.get('rerun') or 0)
    counts = Counter()
    for job, decision, _ in current.values():
        state_name = jobs.get(job, 'waiting_owner')
        if state_name == 'queued' and decision != RULE and decision not in cfg['workers']:
            state_name = 'waiting_configuration'
        if state_name == 'completed':
            evidence = json.loads(results[job])['evidence']
            if any(sha256(Path(e['path']).read_bytes()).hexdigest() != e['sha256'] for e in evidence if Path(e['path']).is_file()) \
                    or not all(Path(e['path']).is_file() for e in evidence):
                state_name = 'evidence_changed'
        counts[state_name] += 1
    return {'gaps': len(selection['decisions']), 'tasks': len(current), 'by_state': dict(counts)}


def same_counts(report, expected):
    require(report.get('gaps_shown'), 'the report shows no figures: ' + str(report.get('reason') or report.get('gaps_why')))
    found = {'gaps': report['gaps']['gaps'], 'tasks': report['gaps']['tasks'],
             'by_state': {row['state']: row['count'] for row in report['gaps']['by_state']}}
    require(found == expected, 'report counts differ from the store: ' + json.dumps(found) + ' against ' + json.dumps(expected))
    require(report['results']['standing'] == expected['by_state'].get('completed', 0)
            and report['results']['withdrawn_now'] == expected['by_state'].get('evidence_changed', 0), 'result counts differ from the store')


def plain(text):
    require('native acceptance has not been established' in text and 'Native acceptance: not established.' in text,
            'the text does not say that nothing is natively accepted')
    require(not re.search(r'[0-9a-f]{17,}', text), 'the text shows a long hash')
    bare = re.sub(r'\[[a-z_]+\]', '', text)
    require(not [name for name in INTERNAL if name in bare], 'the text uses an internal state name without explaining it')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--ranking', type=Path, required=True, help='fixture ranking, for example /tmp/final/Ranking.json')
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    ranking, selection = json.loads(args.ranking.read_bytes()), json.loads(args.selection.read_bytes())
    folder, state, store, guard, output, memory = (root / n for n in ('parts', 'intake', 'store', 'guard', 'output', 'memory'))
    for path in (folder, guard, output, memory):
        path.mkdir()
    shutil.copyfile(P03, folder / 'plain.SLDPRT')
    shutil.copyfile(P04 / 'P04-solidworks-baseline-a.SLDPRT', folder / 'cut.SLDPRT')
    (folder / 'broken.SLDPRT').write_bytes(P03.read_bytes() + b'broken')
    unusable = {'broken.SLDPRT': 'stand-in ranking: the reader stopped before the feature tree'}
    for name, text in (('killed.py', KILLED_WRITER), ('busy.py', BUSY_WRITER), ('old.py', OLD_SUPERVISOR)):
        (root / name).write_text(text, encoding='utf-8')
    stand_in = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', str(root)]
    write(root / 'worker.json', {'fail': [], 'sleep': 0})
    intake = {'folder': str(folder), 'state': str(state), 'revision': revision,
              'reader': {'root': str(args.reader_root), 'revision': args.reader_revision}}
    config = root / 'Gap.json'
    policy = {'intake': intake, 'store': str(store), 'stop_marker': str(guard / 'Stop.json'), 'timeout_seconds': 300,
              'workers': {'investigate_reader': stand_in}, 'rule_workers': {'extrude-midplane': stand_in}}
    write(config, policy)
    watched = (store, state, folder)
    remember = memory / 'Report.json'
    passed = []

    def ok(message):
        passed.append(message)
        print(message, flush=True)

    first = picks(selection)
    batch = seed(intake, ranking, selection, first, unusable, args.reader_revision)
    failing = [row['gap'] for row in json.loads((batch / 'Selection.json').read_bytes())['decisions']
               if row['decision'] == 'investigate_reader'][1]
    write(root / 'worker.json', {'fail': [failing], 'sleep': 0})

    empty, _ = unchanged(watched + (memory,), lambda: facts(config, '--remember', str(remember)))
    require(not empty['gaps_shown'] and not store.exists() and not remember.exists()
            and empty['changes']['compared'] is False, 'a store that never started was reported as current')
    ok('a store that never started reports no figures and creates nothing')

    drain(config)
    scratch = root / 'recount'
    expected = recount(config, store, scratch)
    first_report, raw_json = unchanged(watched, lambda: facts(config, '--remember', str(remember)))
    require(first_report['changes'].get('first') and remember.is_file(), 'the first report did not say there is nothing to compare with')
    same_counts(first_report, expected)
    require('"no_eligible_work"' in raw_json and '"accepted_capabilities": 0' in raw_json, 'the JSON lost what CheckUnattended expects')
    require(first_report['native_acceptance'] == 'not_established' and first_report['accepted_capabilities'] == 0, 'acceptance was claimed')
    parts = first_report['parts']
    require(parts['read'] == ['cut.SLDPRT', 'plain.SLDPRT'] and [r['part'] for r in parts['unusable']] == ['broken.SLDPRT'], 'parts were miscounted')
    waits = {row['waiting_for']: row for row in first_report['waiting']}
    require(any(w.startswith('a SOLIDWORKS capture') and row['count'] == 2 for w, row in waits.items())
            and any(w.startswith('a worker to identify a record class') and row['count'] == 2 for w, row in waits.items())
            and any(w.startswith('a person: an attempt to trace where the reader stops') and row['count'] == 1 for w, row in waits.items()),
            'open gaps were not grouped by what they wait for: ' + json.dumps(sorted(waits)))
    require(all(row['resume'] for row in first_report['waiting']), 'a group has no resume action')
    ok(f"counts equal an independent recount: {expected['gaps']} gaps, {expected['tasks']} tasks, {json.dumps(expected['by_state'], sort_keys=True)}")
    ok('the first report says there is nothing to compare with, and the JSON keeps what CheckUnattended expects')

    text = unchanged(watched, lambda: status(config).stdout)
    plain(text)
    again = unchanged(watched, lambda: (status(config).stdout, status(config, '--json').stdout, status(config, '--json').stdout))
    require(again[0] == text and again[1] == again[2], 'two reports of an unchanged store differ')
    ok('the text is plain English without hashes or unexplained state names, and repeats byte for byte')

    for inside in (store / 'Report.json', state / 'Report.json', store):
        run = unchanged(watched, lambda: status(config, '--remember', str(inside), codes=(1,)))
        require('must be kept outside' in run.stderr, 'a remembered report inside the store was not refused: ' + run.stderr)
    folder_report, _ = facts(config, '--remember', str(memory))
    require((memory / 'ProgressReport.json').is_file() and folder_report['changes'].get('first'), 'a named folder was not used')
    ok('a remembered report inside the store or intake state is refused; a named folder is used')

    ledger = store / 'ledger.sqlite3'
    killed = subprocess.Popen([sys.executable, '-B', str(root / 'killed.py'), str(ledger)], stdout=subprocess.PIPE)
    killed.stdout.readline()
    killed.kill()
    killed.wait()
    require(Path(str(ledger) + '-journal').is_file(), 'the killed writer left no journal')
    try:
        with sqlite3.connect(ledger.as_uri() + '?mode=ro', uri=True) as db:
            db.execute('SELECT COUNT(*) FROM jobs').fetchone()
        conflict = 'a read-only connection read it'
    except sqlite3.OperationalError as error:
        conflict = 'a read-only connection is refused: ' + str(error)
    hot, _ = unchanged(watched, lambda: facts(config, '--remember', str(remember)))
    same_counts(hot, expected)
    require(hot['changes']['compared'] and not any(hot['changes'][k] for k in ('moved', 'new_gaps', 'removed_gaps', 'new_parts',
            'removed_parts', 'changed_parts', 'new_results', 'withdrawn_results')), 'the half-written change appeared in the report')
    require(Path(str(ledger) + '-journal').is_file(), 'the journal was rolled back in the store')
    ok('a killed writer\'s journal is read through a private copy; the store and its journal stay as they were (' + conflict + ')')
    drain(config)
    with sqlite3.connect(ledger) as db:
        require(not db.execute("SELECT 1 FROM sqlite_master WHERE name='filler'").fetchone(), 'the next wake did not roll the journal back')

    result = json.loads(next((store / 'gap-attempts').glob('*/result.json')).read_bytes())
    evidence = Path(result['evidence'][0]['path'])
    evidence.write_bytes(evidence.read_bytes() + b' ')
    withdrawn, _ = unchanged(watched, lambda: facts(config, '--remember', str(remember)))
    same_counts(withdrawn, recount(config, store, scratch))
    change = withdrawn['changes']
    require(withdrawn['results']['withdrawn_now'] == 1 and [r['why'] for r in change['withdrawn_results']] == ['its evidence changed']
            and [(m['from'], m['to'], m['count']) for m in change['moved']] == [('completed', 'evidence_changed', 1)],
            'a withdrawn result was not reported: ' + json.dumps(change))
    ok('a result whose evidence changed is reported as withdrawn, and as a task that moved state')

    policy['workers']['identify_class'] = stand_in
    write(config, policy)
    shutil.copyfile(P04 / 'P04-solidworks-edit-width_mm-44.SLDPRT', folder / 'later.SLDPRT')
    seed(intake, ranking, selection, picks(selection, 1), unusable, args.reader_revision)
    stale, _ = unchanged(watched, lambda: facts(config))
    require(stale['current']['folder_changed_since_ranking'] is True and not stale['current']['up_to_date']
            and any('changed since this ranking' in n for n in stale['current']['notes'])
            and any('not in the queue yet' in n for n in stale['current']['notes']), 'an old batch was presented as current')
    ok('a folder that changed since the ranking is named, and so is work not yet in the queue')
    drain(config)
    grown, _ = unchanged(watched, lambda: facts(config, '--remember', str(remember)))
    same_counts(grown, recount(config, store, scratch))
    change = grown['changes']
    moves = {(m['from'], m['to']): m['count'] for m in change['moved']}
    require(change['new_parts'] == ['later.SLDPRT'] and len(change['new_gaps']) == 1 and len(change['new_results']) == 4
            and moves == {('waiting_configuration', 'completed'): 2, ('evidence_changed', 'completed'): 1} and not change['withdrawn_results'],
            'changes since the last report are wrong: ' + json.dumps(change))
    require(grown['results']['withdrawn_before_and_repeated'] == 1, 'the repeated result is not counted')
    ok('a new part, a new gap, tasks that moved state and four new results are reported')
    (folder / 'later.SLDPRT').unlink()
    drain(config)
    shrunk, _ = unchanged(watched, lambda: facts(config, '--remember', str(remember)))
    change = shrunk['changes']
    require(change['removed_parts'] == ['later.SLDPRT'] and len(change['removed_gaps']) == 1
            and [r['why'] for r in change['withdrawn_results']] == ['the ranking, reader or worker changed, so it no longer counts'],
            'a removed part was not reported: ' + json.dumps(change))
    ok('a removed part, its gap and its result that no longer counts are reported')

    kept = remember.read_bytes()
    (folder / 'unranked.SLDPRT').write_bytes(P03.read_bytes() + b'unranked')
    policy['intake']['timeout_seconds'] = 1
    write(config, policy)
    gap(config)
    reason = json.loads((state / 'Failure.json').read_bytes())['reason']
    failed, raw_json = unchanged(watched + (memory,), lambda: facts(config, '--remember', str(remember)))
    require(failed['current']['intake_failed'] and not failed['gaps_shown'] and failed['parts']['from_last_ranking']
            and json.loads(raw_json)['pipeline']['reason'] == 'intake step failed: ' + reason
            and '"verified_results": 1' not in raw_json and remember.read_bytes() == kept,
            'a failed intake showed the batch before it as current')
    ok('a failed intake is named, no earlier figures are shown as current, and the remembered report is kept')
    (folder / 'unranked.SLDPRT').unlink()
    policy['intake'].pop('timeout_seconds')
    write(config, policy)
    drain(config)
    expected = recount(config, store, scratch)

    writer = subprocess.Popen([sys.executable, '-B', str(root / 'busy.py'), str(ledger), '4'], stdout=subprocess.PIPE, text=True)
    busy_reports = 0
    while writer.poll() is None:
        report, _ = facts(config)
        same_counts(report, expected)
        busy_reports += 1
    counts = json.loads(writer.stdout.read())
    require(counts['busy'] == 0 and counts['commits'] > 0 and busy_reports > 0, 'the report blocked a writer: ' + json.dumps(counts))
    ok(f"{busy_reports} reports beside a writer that committed {counts['commits']} times never blocked it")

    policy['workers']['incomplete_controls'] = stand_in
    write(config, policy)
    write(root / 'worker.json', {'fail': [failing], 'sleep': 4})
    write(guard / 'Status.json', {'status': 'settled', 'pending_capture_batches': 0,
                                  'reason': 'no eligible progress-qualified successor cohort'})
    supervised = guard / 'SupervisorConfig.json'
    write(supervised, {'revision': revision, 'output': str(output), 'workers': {},
                       'snapshot': sha256((guard / 'Status.json').read_bytes()).hexdigest(),
                       'gap_progress': {'config': str(config), 'sha256': sha256(config.read_bytes()).hexdigest()}})
    process = launch(AUTHOR / 'SuperviseResearch.py', supervised)
    seen_running = 0
    try:
        wait_for(lambda: (output / 'Supervisor.json').is_file() or process.poll() is not None, 'the supervisor did not start', 120)
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            report, _ = facts(config, '--supervisor', str(output / 'Supervisor.json'))
            if report.get('gaps_shown') and report['current']['supervisor_running'] and any(
                    row['waiting_for'] == 'the attempt that is running now' for row in report['waiting']):
                seen_running += 1
            worker_state = read(output / 'Supervisor.json').get('workers', {}).get('gap_progress', {})
            if seen_running and worker_state.get('state') == 'waiting' and report.get('gaps_shown') and not any(
                    row['waiting_for'] in ('the attempt that is running now', 'its turn to run') for row in report['waiting']):
                break
            if process.poll() is not None:
                break
        if process.poll() is not None:
            raise ValueError('the supervisor stopped: ' + process.stderr.read()[-1500:])
        require(seen_running, 'no report saw the supervisor run a task')
        settled, _ = facts(config, '--supervisor', str(output / 'Supervisor.json'))
        same_counts(settled, recount(config, store, scratch))
        require(settled['current']['supervisor_running'] is True and settled['current']['heartbeat'] == 'fresh'
                and settled['current']['up_to_date'], 'a running supervisor was not recognised: ' + json.dumps(settled['current']))
        require(read(output / 'Supervisor.json')['workers']['gap_progress']['state'] == 'waiting', 'the supervisor held its gap work')
    finally:
        if process.poll() is None:
            stop(process, guard)
    ok(f'reports read the store while the real supervisor ran a task ({seen_running} saw it running); its work settled and the counts match')
    stopped, _ = unchanged(watched + (output, guard), lambda: facts(config, '--supervisor', str(output / 'Supervisor.json')))
    require(stopped['current']['supervisor_running'] is False and any('not running' in n for n in stopped['current']['notes']),
            'a stopped supervisor was not named')
    (guard / 'Stop.json').unlink()
    old = root / 'old-supervisor'
    old.mkdir()
    holder = subprocess.Popen([sys.executable, '-B', str(root / 'old.py'), str(old)], stdout=subprocess.PIPE)
    try:
        holder.stdout.readline()
        aged, _ = unchanged((old,), lambda: facts(config, '--supervisor', str(old / 'Supervisor.json')))
    finally:
        holder.kill()
        holder.wait()
    require(aged['current']['supervisor_running'] is True and aged['current']['heartbeat'] == 'old'
            and any('heartbeat' in n for n in aged['current']['notes']), 'an old heartbeat was not named')
    ok('a stopped supervisor and a supervisor with an old heartbeat are named')

    print(json.dumps({'result': 'PASS', 'passed': len(passed), 'revision': revision, 'platform': sys.platform,
                      'stand_ins': 'offline workers, the ranking of each batch, a killed and a busy database writer, a supervisor with an old heartbeat',
                      'capture': 'not run', 'native_acceptance': 'not_established'}, indent=2))
    return 0


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--worker':
        sys.exit(worker(sys.argv[2]))
    sys.exit(main())
