# SPDX-License-Identifier: MIT
"""Run the reader stop worker under the real supervisor, kill it, refuse reserved parts and repeat a report."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
AUTHOR = HERE.parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(AUTHOR), str(HERE.parents[2])]
from CheckGapProgress import write
from CheckGapSupervision import launch, read, require, stop, wait_for
from ExposureStore import ExposureStore
from GapProgress import inputs
from ReaderStopWorker import locate

WORKER = HERE / 'ReaderStopWorker.py'
# The order is the queue order: a worker that is killed, a gap whose parts are all reserved,
# a supervisor that is killed, and a gap that is investigated to the end.
GAPS = (('relationship_comparison', 'origin chain profile'),
        ('relationship_comparison', 'unsupported SOLIDWORKS body class moNotesAreaFtrFolder_c'),
        ('relationship_comparison', 'unsupported SOLIDWORKS body class moRelation_c'),
        ('directions', 'unsupported SOLIDWORKS body class moRelation_c'))
CASES = ROOT / 're/solidworks/SavedEdit20261207/Cases'
P03 = ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT'
NAMED = ROOT / 're/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/CUBIERTA.SLDPRT'
QUARANTINE = ROOT / 're/solidworks/examples/.SLDPRT/example.SLDPRT'


def fixture(root, ranking, selection):
    chosen = []
    for stage, reason in GAPS:
        index = next(i for i, (d, g) in enumerate(zip(selection['decisions'], ranking['ranked']))
                     if d['decision'] == 'investigate_reader' and g['stage'] == stage and g['reason'].startswith(reason))
        chosen.append(index)
    ranked = dict(ranking, ranked=[ranking['ranked'][i] for i in chosen])
    write(root / 'Ranking.json', ranked)
    write(root / 'Selection.json', dict(selection, decisions=[selection['decisions'][i] for i in chosen], batches={}, experiments={},
                                        ranking_sha256=sha256((root / 'Ranking.json').read_bytes()).hexdigest()))
    return ranked['ranked']


def ledger(store):
    database = store / 'ledger.sqlite3'
    if not database.is_file():
        return {}, None
    # Writable, so a journal left by a killed writer is rolled back instead of read half written.
    db = sqlite3.connect(database.as_uri() + '?mode=rw', uri=True, timeout=30)
    try:
        jobs = {row[0]: row[1:] for row in db.execute("SELECT id,state,attempts,reason FROM jobs WHERE kind LIKE 'gap.%'")}
        session = db.execute("SELECT job,pid FROM gap_sessions WHERE phase='claimed' AND pid IS NOT NULL").fetchone()
    except sqlite3.OperationalError:
        return {}, None
    finally:
        db.close()
    return jobs, session


def direct(args, output, *options):
    command = [sys.executable, '-B', str(WORKER), '--reader-root', str(args.reader_root), '--reader-revision', args.reader_revision,
               '--output', str(output), *map(str, options)]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', timeout=1200)


def group_gone(pid):
    if sys.platform == 'win32':
        return True
    try:
        os.killpg(pid, 0)
        return False
    except ProcessLookupError:
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--ranking', type=Path, required=True, help='finished Ranking.json with investigate_reader gaps')
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    gaps = fixture(root, read(args.ranking), read(args.selection))
    store, guard, output = root / 'store', root / 'guard', root / 'output'
    guard.mkdir()
    output.mkdir()
    exposure = ExposureStore(str(root / 'Exposure.sqlite3'))
    held_parts = sorted(gaps[1]['usable_sources']) + sorted(gaps[3]['usable_sources'])[:2]
    exposure.Reserve('reader-stop-check', ['archive:' + pin for pin in held_parts], 'validation:reader-stop-check')
    exposure.close()
    argv = [sys.executable, '-B', str(WORKER), '--reader-root', str(args.reader_root), '--reader-revision', args.reader_revision,
            '--output', str(root / 'reports'), '--limit', '2', '--passing', '1', '--exposure-store', str(root / 'Exposure.sqlite3')]
    gap = root / 'Gap.json'
    write(gap, {'selection': str(root / 'Selection.json'), 'ranking': str(root / 'Ranking.json'), 'store': str(store),
                'stop_marker': str(guard / 'Stop.json'), 'timeout_seconds': 1800, 'workers': {'investigate_reader': argv}})
    items = inputs(gap)[2]
    ids = [item['id'] for item in items]
    write(guard / 'Status.json', {'status': 'settled', 'pending_capture_batches': 0,
                                  'reason': 'no eligible progress-qualified successor cohort'})
    config = guard / 'SupervisorConfig.json'
    write(config, {'revision': revision, 'output': str(output), 'workers': {},
                   'snapshot': sha256((guard / 'Status.json').read_bytes()).hexdigest(),
                   'gap_progress': {'config': str(gap), 'sha256': sha256(gap.read_bytes()).hexdigest()}})
    passed = []
    def ok(message):
        passed.append(message)
        print(message, flush=True)
    def running(job):
        jobs, session = ledger(store)
        return session if session and session[0] == job else None
    def settled(job):
        return ledger(store)[0].get(job, ('queued',))[0] not in ('queued', 'running')
    process = launch(AUTHOR / 'SuperviseResearch.py', config)
    try:
        _, victim = wait_for(lambda: running(ids[0]), 'the first investigation did not start by itself', 300)
        os.kill(victim, signal.SIGTERM if sys.platform == 'win32' else signal.SIGKILL)
        wait_for(lambda: ledger(store)[0][ids[0]][0] == 'waiting_evidence', 'the killed worker was not held', 300)
        ok('worker killed during an investigation: the job was held, not completed')

        wait_for(lambda: running(ids[2]), 'the third investigation did not start by itself', 900)
        process.kill()
        process.communicate(timeout=30)
        process = launch(AUTHOR / 'SuperviseResearch.py', config)
        wait_for(lambda: settled(ids[2]), 'the replacement supervisor lost the running investigation', 1800)
        ok('supervisor killed during an investigation: a new supervisor settled it as ' + ledger(store)[0][ids[2]][0])

        wait_for(lambda: settled(ids[3]), 'the last investigation did not settle', 1800)
        jobs = ledger(store)[0]
        require(jobs[ids[3]][0] == 'completed', 'the last investigation did not complete: ' + json.dumps(jobs[ids[3]]))
        report = wait_for(lambda: (r := read(store / 'GapProgress.json')) and (r.get('last_verified_progress') or {}).get('id') == ids[3] and r,
                          'the completed investigation was not published', 300)
        require(all(jobs[job][1] == 1 for job in ids), 'a job ran more than once: ' + json.dumps(jobs))
        state, _, reason = jobs[ids[1]]
        require(state == 'waiting_evidence' and 'exposure store reserves it' in reason and 'stays open' in reason, 'reserved gap was not refused: ' + reason)
        ok('a gap whose usable parts are all reserved was refused before any read: ' + reason[:120])
        state, _, reason = jobs[ids[3]]
        require(state == 'completed' and 'stays open' in reason and 'no fix is claimed' in reason, 'unexpected final result: ' + state + ' ' + reason)
        evidence = {Path(e['path']).name: Path(e['path']) for e in report['last_verified_progress']['evidence']}
        result = json.loads(evidence['ReaderStops.json'].read_bytes())
        found, = result['gaps']
        group = found['groups'][0]['example']['stop']
        require(group['reader_frame']['module'].endswith('CheckBodyMut.py') and group['position']['stream'] == 'Contents/Config-0'
                and type(group['position']['stream_offset']) is int and found['gap_status'] == 'open' and result['fix_claimed'] is False,
                'stop function or position missing: ' + json.dumps(group)[:600])
        refused = [r for r in result['sources']['refused'] if 'exposure store reserves it' in r['reason']]
        require(len(refused) == 2 and not {r['sha256'] for r in refused} & {s['sha256'] for s in result['sources']['read']},
                'reserved parts were read: ' + json.dumps(result['sources']))
        ok(f"investigation completed under the supervisor: {group['exception']} in {group['reader_frame']['function']} line "
           f"{group['reader_frame']['line']}, {group['position']['stream']} offset {group['position']['stream_offset']}; "
           f"2 reserved parts refused; the gap stays open")

        item = items[3]
        env = dict(os.environ, PYTHONUTF8='1', GAP_JOB=ids[3], GAP_INDEX=str(item['rank']), GAP_PHASE='', GAP_WORKER=item['identity']['worker'] or '',
                   GAP_RULE_KEY='', GAP_RERUN='', GAP_SELECTION=str(root / 'Selection.json'), GAP_RANKING=str(root / 'Ranking.json'),
                   GAP_RESULT=str(root / 'repeat-result.json'))
        again = list(argv)
        again[again.index('--output') + 1] = str(root / 'repeat')
        subprocess.run(again, cwd=str(gap.parent), env=env, capture_output=True, timeout=1800, check=True)
        repeated = json.loads((root / 'repeat-result.json').read_bytes())
        folder = Path(next(e['path'] for e in repeated['evidence'] if e['path'].endswith('ReaderStops.json'))).parent
        require(repeated['outcome'] == 'completed' and all((folder / n).read_bytes() == evidence[n].read_bytes() for n in ('ReaderStops.json', 'ReaderStops.md')),
                'repeated queue report differs')
        ok('the same queue job run again gave a byte-identical JSON and Markdown report')
        stop(process, guard)
        require(group_gone(victim), 'processes of the killed worker remain')
        ok('no process of the killed worker remains')
    finally:
        if process.poll() is None:
            stop(process, guard)

    for path, why in ((NAMED, 'path names a reserved set'), (QUARANTINE, 'corpus marks it holdout or quarantine')):
        refused = direct(args, root / 'refused', '--source', path, '--reason', 'anything')
        require(refused.returncode == 2 and why in refused.stderr and not (root / 'refused').exists(), 'reserved part was not refused: ' + refused.stderr)
    held = sorted(gaps[3]['usable_sources'])[0]
    part = next(p for p in map(locate, read(args.ranking)['parts'][held]['paths']) if p is not None)
    refused = direct(args, root / 'refused', '--exposure-store', root / 'Exposure.sqlite3', '--source', part, '--reason', 'moRelation_c')
    require(refused.returncode == 2 and 'exposure store reserves it' in refused.stderr, 'exposure reservation was not refused: ' + refused.stderr)
    ok('direct mode refused a part by name, by corpus split and by exposure reservation without reading it')

    reports = []
    for name in ('direct-a', 'direct-b'):
        run = direct(args, root / name, '--source', CASES / 'Case03.SLDPRT', '--compare', P03, '--reason', 'origin chain profile')
        require(run.returncode == 0, 'direct mode failed: ' + run.stderr[-1500:])
        reports.append(json.loads(run.stdout.strip().splitlines()[-1]))
    first, second = (Path(r['report']) for r in reports)
    require(first.read_bytes() == second.read_bytes() and first.with_suffix('.md').read_bytes() == second.with_suffix('.md').read_bytes(),
            'direct reports differ')
    stop_ = json.loads(first.read_bytes())['gaps'][0]['groups'][0]['example']['stop']
    require(stop_['raising_frame']['module'].endswith('TypedSupports.py') and stop_['reader_frame'] is None, 'unexpected direct stop: ' + json.dumps(stop_)[:400])
    ok('direct mode gave the same report twice byte for byte; the origin chain stop is raised by research code, not by the reader')
    print(json.dumps({'result': 'PASS', 'passed': len(passed), 'revision': revision, 'platform': sys.platform,
                      'simulated': 'supervisor polling interval only', 'native_acceptance': 'not_established'}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        import traceback
        traceback.print_exc()
        print(json.dumps({'result': 'FAIL', 'error': str(error)[:2000]}), file=sys.stderr)
        sys.exit(1)
