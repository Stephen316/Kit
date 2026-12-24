# SPDX-License-Identifier: MIT
"""Run the reader stop worker under the real supervisor, kill it, refuse reserved parts and repeat a report."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import signal
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
AUTHOR = HERE.parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(AUTHOR), str(HERE.parents[2])]
from CheckGapProgress import write
from CheckGapSupervision import read, require, stop, wait_for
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
P04 = ROOT / 're/automation/PairedCaptures/P04/solidworks-c1986308375a/P04-solidworks-plane-yz.SLDPRT'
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


def guarded_worker(mode, *options):
    blocked = set(read(Path(mode))) if mode not in ('all', 'interrupt') else set()
    def guard(event, args):
        if event != 'open' or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = Path(os.fsdecode(args[0]))
        if (mode == 'all' and path.suffix.lower() == '.sldprt') or str(path) in blocked:
            raise AssertionError('check intercepted a forbidden part open: ' + str(path))
        if mode == 'interrupt' and path.name == 'ReaderStops.md':
            os._exit(97)
    sys.addaudithook(guard)
    sys.argv = [str(WORKER), *options]
    runpy.run_path(str(WORKER), run_name='__main__')


def worker_command(mode):
    flags = ['-X', 'utf8', '-B']
    return [sys.executable, *flags, str(Path(__file__).resolve()), '--guard-worker', str(mode)] if mode else [
        sys.executable, *flags, str(WORKER)]


def direct(args, output, *options, guard=None):
    command = [*worker_command(guard), '--reader-root', str(args.reader_root), '--reader-revision', args.reader_revision,
               '--output', str(output), *map(str, options)]
    return subprocess.run(command, cwd=ROOT, capture_output=True, encoding='utf-8', timeout=1200)


def launch(script, config):
    command = [sys.executable, '-X', 'utf8', '-B', str(HERE / 'CheckGapSupervision.py'), '--serve', str(script), str(config)]
    return subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8')


def path_for(parts, pin):
    return next(p for p in map(locate, parts[pin]['paths']) if p is not None)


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
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], encoding='utf-8').strip()
    ranking = read(args.ranking)
    gaps = fixture(root, ranking, read(args.selection))
    store, guard, output = root / 'store', root / 'guard', root / 'output'
    guard.mkdir()
    output.mkdir()
    exposure = ExposureStore(str(root / 'Exposure.sqlite3'))
    held_parts = sorted(gaps[1]['usable_sources']) + sorted(gaps[3]['usable_sources'])[:2]
    exposure.Reserve('reader-stop-check', ['archive:' + pin for pin in held_parts], 'validation:reader-stop-check')
    exposure.close()
    no_open = root / 'NoPartOpen.json'
    write(no_open, [str(path_for(ranking['parts'], pin)) for pin in sorted(set(held_parts))])
    argv = [*worker_command(no_open), '--reader-root', str(args.reader_root), '--reader-revision', args.reader_revision,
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
        if process.poll() is not None:
            out, err = process.communicate()
            raise ValueError('supervisor exited before running an investigation: ' + err[-1500:] + out[-500:])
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
                and type(group['position']['stream_offset']) is int and group['position']['exposed_by'].startswith('RAISE event:')
                and found['gap_status'] == 'open' and result['fix_claimed'] is False,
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
        subprocess.run(again, cwd=str(gap.parent), env=env, capture_output=True, encoding='utf-8', timeout=1800, check=True)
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

    def refuses(path, why, comparison=False, *extra):
        options = ('--source', P03, '--compare', path) if comparison else ('--source', path)
        rejected = direct(args, root / 'refused', *options, '--reason', 'anything', *extra, guard='all')
        require(rejected.returncode == 2 and why in rejected.stderr and not (root / 'refused').exists(),
                'expected admission refusal without opening a part: ' + rejected.stderr)
    held = path_for(ranking['parts'], sorted(gaps[3]['usable_sources'])[0])
    for comparison in (False, True):
        refuses(NAMED, 'path names a reserved set', comparison)
        refuses(QUARANTINE, 'corpus marks it holdout or quarantine', comparison)
        refuses(held, 'exposure store reserves it', comparison, '--exposure-store', root / 'Exposure.sqlite3')
    guarded = subprocess.run([*worker_command('all'), '--probe'],
                             input=json.dumps({'reader': str(args.reader_root), 'revision': args.reader_revision, 'source': str(held),
                                               'sha256': sorted(gaps[3]['usable_sources'])[0],
                                               'exposure_store': str(root / 'Exposure.sqlite3')}),
                             cwd=ROOT, capture_output=True, encoding='utf-8', timeout=30)
    require(guarded.returncode != 0 and 'probe source refused' in guarded.stderr and 'exposure store reserves it' in guarded.stderr,
            'probe did not refuse before opening the part: ' + guarded.stderr)
    ok('open guards passed for the queued reservations, direct sources and comparisons, and a direct probe')
    with tempfile.TemporaryDirectory(prefix='.reader-check-', dir=ROOT) as folder:
        scratch = Path(folder)
        plain = scratch / 'untracked.SLDPRT'
        plain.write_text('synthetic placeholder', encoding='utf-8')
        special = scratch / 'nonregular.SLDPRT'
        if hasattr(os, 'mkfifo'):
            os.mkfifo(special)
        else:
            special.mkdir()
        refuses(plain, 'not tracked in this repository', True)
        refuses(special, 'not a regular file', True)
        alias = scratch / 'redirect.SLDPRT'
        try:
            alias.symlink_to(P03)
        except OSError as error:
            if sys.platform != 'win32' or getattr(error, 'winerror', None) != 1314:
                raise
            refuses(P03.parent / '..' / P03.parent.name / P03.name, 'not a part path in this repository', True)
        else:
            refuses(alias, 'path redirects', True)
    ok('direct mode rejected untracked, redirected and non-regular inputs before opening any part')

    def result(run):
        require(run.returncode == 0, 'direct mode failed: ' + run.stderr[-1500:])
        return Path(json.loads(run.stdout.strip().splitlines()[-1])['report'])
    source = CASES / 'Case03.SLDPRT'
    options = ('--source', source, '--compare', P03, '--reason', 'origin chain profile')
    destination = root / 'direct-a'
    interrupted = direct(args, destination, *options, guard='interrupt')
    require(interrupted.returncode == 97 and not list(destination.glob('direct-*'))
            and list(destination.glob('.pending-*/ReaderStops.json')), 'interrupted direct run exposed a final or did not reach the publication test')
    first = result(direct(args, destination, *options))
    ok('direct publication interrupted after staging JSON: no final directory; same output reran to completion')
    second = result(direct(args, root / 'direct-b', *options, '--source', source, '--compare', source, '--limit', '1'))
    require(first.read_bytes() == second.read_bytes() and first.with_suffix('.md').read_bytes() == second.with_suffix('.md').read_bytes(),
            'direct reports differ when repeating source bytes')
    direct_report = json.loads(first.read_bytes())
    gap_, = direct_report['gaps']
    item = gap_['groups'][0]['example']
    stop_ = item['stop']
    require(len(direct_report['sources']['read']) == len(gap_['reproduced_on']) == gap_['groups'][0]['sources'] == 1,
            'duplicate source counted more than once')
    require(stop_['raising_frame']['module'].endswith('TypedSupports.py') and stop_['reader_frame'] is None
            and stop_['position']['stream_offset'] == 'unresolved' and stop_['position']['exposed_by'] is None,
            'unexpected direct stop: ' + json.dumps(stop_)[:400])
    ok('duplicate source and source-as-comparison produced a byte-identical report with one source; research stop has no borrowed offset')
    check, = gap_['comparison']['controls'][0]['checks']
    require(item['predicate']['condition'] == 'len(relations) != 1' and item['predicate']['values'] == {'relation_count': 0}
            and check['classification'] == 'check_reached_without_target_stop' and check['executions'] > 0 and check['rejections'] == 0
            and check['values'] == [{'relation_count': 1}] and 'owner_start' not in json.dumps(gap_['likely_cause']),
            'relation-count guard evidence or comparison is wrong: ' + json.dumps([item['predicate'], check, gap_['likely_cause']]))
    ok(f"relation-count guard: Case03 has 0; P03 has 1 across {check['executions']} check execution(s); owner_start is not a cause")

    relation = result(direct(args, root / 'p04', '--source', P04, '--compare', P03,
                             '--stage', 'directions', '--reason', 'unsupported SOLIDWORKS body class moRelation_c'))
    gap_, = json.loads(relation.read_bytes())['gaps']
    item = gap_['groups'][0]['example']
    stop_, predicate_ = item['stop'], item['predicate']
    position = stop_['position']
    require(stop_['raising_frame']['function'] == 'CheckBodyMut' and stop_['raising_frame']['line'] == 15
            and position['stream'] == 'Contents/Config-0' and position['record_start'] == 3352 and position['stream_offset'] == 3370
            and position['exposed_by'].startswith('RAISE event: ReaderValue') and predicate_['values'] ==
            {'class': 'moRelation_c', 'schema': 1, 'allowed_schemas': []}, 'P04 did not retain the exact raise-site position and predicate')
    check, = gap_['comparison']['controls'][0]['checks']
    require(check['classification'] == 'absence_control' and check['executions'] == check['rejections'] == 0,
            'P03 never reached the moRelation_c guard and must be an absence control: ' + json.dumps(check))
    ok('P04 plane-YZ: CheckBodyMut line 15, Contents/Config-0 offset 3370, record start 3352; P03 is an absence control (0 executions)')
    print(json.dumps({'result': 'PASS', 'passed': len(passed), 'revision': revision, 'platform': sys.platform,
                      'simulated': 'supervisor polling interval only', 'native_acceptance': 'not_established'}, indent=2))


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--guard-worker':
        guarded_worker(*sys.argv[2:])
        sys.exit(0)
    try:
        main()
    except Exception as error:
        import traceback
        traceback.print_exc()
        print(json.dumps({'result': 'FAIL', 'error': str(error)[:2000]}), file=sys.stderr)
        sys.exit(1)
