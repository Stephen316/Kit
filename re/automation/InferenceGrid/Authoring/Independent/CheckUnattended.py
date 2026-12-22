# SPDX-License-Identifier: MIT
"""Start the real supervisor on a parts folder, interfere with it, and check that it carries on by itself."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
from CheckGapProgress import write
from CheckGapSupervision import AUTHOR, launch, read, require, stop, wait_for

P04 = ROOT / 're/automation/PairedCaptures/P04/solidworks-c1986308375a'
PARTS = {'plain.SLDPRT': ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT',
         'cut.SLDPRT': P04 / 'P04-solidworks-baseline-a.SLDPRT',
         'midplane.SLDPRT': ROOT / 're/solidworks/CatalogueEndModes/Fixtures/Baseline.SLDPRT'}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--replay-argv', type=Path, help='trusted rule replay command, passed to the rule worker')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    guard, output, folder, store = (root / n for n in ('guard', 'output', 'parts', 'store'))
    for path in (guard, output, folder):
        path.mkdir()
    for name, source in PARTS.items():
        shutil.copyfile(source, folder / name)
    reader = ['--reader-root', str(args.reader_root), '--reader-revision', args.reader_revision]
    rule = [sys.executable, '-B', str(HERE / 'RuleWorker.py'), *reader, '--output', str(root / 'rule'), '--rule-store', str(root / 'rules')]
    if args.replay_argv:
        rule += ['--replay-argv', str(args.replay_argv.resolve())]
    gap = root / 'Gap.json'
    write(gap, {'intake': {'folder': str(folder), 'state': str(root / 'intake'), 'revision': revision,
                           'reader': {'root': str(args.reader_root), 'revision': args.reader_revision}},
                'store': str(store), 'stop_marker': str(guard / 'Stop.json'), 'timeout_seconds': 1800,
                'workers': {'retained_controls': [sys.executable, '-B', str(HERE / 'RetainedWorker.py'), *reader, '--output', str(root / 'retained')]},
                'rule_workers': {'extrude-midplane': rule}})
    write(guard / 'Status.json', {'status': 'settled', 'pending_capture_batches': 0,
                                  'reason': 'no eligible progress-qualified successor cohort'})
    config = guard / 'SupervisorConfig.json'
    write(config, {'revision': revision, 'output': str(output), 'workers': {},
                   'snapshot': sha256((guard / 'Status.json').read_bytes()).hexdigest(),
                   'gap_progress': {'config': str(gap), 'sha256': sha256(gap.read_bytes()).hexdigest()}})
    report = lambda: read(store / 'GapProgress.json')

    def jobs():
        if not (store / 'ledger.sqlite3').is_file():
            return {}
        with sqlite3.connect((store / 'ledger.sqlite3').as_uri() + '?mode=ro', uri=True, timeout=10) as db:
            return {row[0]: row[1:] for row in db.execute("SELECT id,kind,state,attempts,reason FROM jobs WHERE kind LIKE 'gap.%'")}

    def running(decision):
        with sqlite3.connect((store / 'ledger.sqlite3').as_uri() + '?mode=ro', uri=True, timeout=10) as db:
            row = db.execute("SELECT job,pid FROM gap_sessions WHERE phase='claimed' AND pid IS NOT NULL").fetchone()
        return row if row and jobs()[row[0]][0].endswith('.' + decision) else None

    def drained(batch=None):
        worker = read(output / 'Supervisor.json').get('workers', {}).get('gap_progress', {})
        value = report()
        return (worker.get('state') == 'waiting' and not value.get('next_action') and not value.get('running')
                and (batch is None or read(root / 'intake/Current.json').get('batch') != batch) and value)

    passed = []
    total = 3 if args.replay_argv else 2
    def ok(message):
        passed.append(message)
        print(message, flush=True)
    process = launch(AUTHOR / 'SuperviseResearch.py', config)
    try:
        first = wait_for(lambda: report().get('discovery', {}).get('verified_results') and report(), 'no result without help', 900)
        require(first['last_verified_progress']['decision'] == 'retained_controls', 'unexpected first result')
        ok('parts were read and ranked, and the first eligible experiment completed')

        rule_job, _ = wait_for(lambda: running('offline_rule'), 'the frozen rule did not start by itself', 300)
        process.kill(); process.communicate(timeout=20)
        process = launch(AUTHOR / 'SuperviseResearch.py', config)
        wait_for(lambda: jobs()[rule_job][1] not in ('queued', 'running'), 'the replacement supervisor lost the running rule', 900)
        ok('the frozen rule started by itself and settled although its supervisor was killed')

        job, pid = wait_for(lambda: running('retained_controls'), 'the next task did not start by itself', 300)
        os.kill(pid, signal.SIGTERM if sys.platform == 'win32' else signal.SIGKILL)
        wait_for(lambda: jobs()[job][1] == 'waiting_evidence', 'killed worker was not held', 120)
        ok('the next task started by itself; its killed worker was held')
        settled = wait_for(drained, 'the queue did not drain', 1800)
        before = jobs()
        require(before[job][2] == 1, 'held task was repeated without new evidence')
        rules = {k: v for k, v in before.items() if v[0].endswith('.offline_rule')}
        require(len(rules) == 1 and next(iter(rules.values()))[2] == 1, 'rule was not evaluated exactly once')
        _, rule_state, _, rule_reason = rules[rule_job]
        require('disclosed' in rule_reason.lower() and 'validated at disclosed_disjoint' in rule_reason, 'rule evidence level is not stated: ' + rule_reason)
        require(rule_state == ('completed' if args.replay_argv else 'waiting_evidence'), 'unexpected rule state ' + rule_state + ': ' + rule_reason)
        ok('the midplane rule was evaluated exactly once at its true evidence level: ' + rule_state)
        require(any(row['decision'] == 'exposure_held' and row['state'] == 'waiting_owner' for row in settled['blocked']), 'capture was not left to its owner')
        ok('capture for the same gap stayed with its owner')

        batch = read(root / 'intake/Current.json')['batch']
        shutil.copyfile(P04 / 'P04-solidworks-edit-width_mm-44.SLDPRT', folder / 'arrived-later.SLDPRT')
        settled = wait_for(lambda: drained(batch), 'a new part was not processed', 1800)
        after = jobs()
        require(after[rule_job] == before[rule_job], 'unaffected work was repeated')
        ids = {row['id'] for row in settled['blocked']} | {settled['last_verified_progress']['id']}
        require(settled['discovery']['verified_results'] == total and job not in ids and all(v[2] <= 1 for v in after.values()),
                'affected experiments were not completed once: ' + json.dumps(settled['counts_by_state']))
        ok('a new part was picked up; both affected experiments completed once and unaffected work was kept')

        result = subprocess.run([sys.executable, '-B', str(HERE / 'PipelineStatus.py'), '--config', str(gap), '--json'],
                                capture_output=True, text=True, timeout=300)
        require('"no_eligible_work"' in result.stdout and '"accepted_capabilities": 0' in result.stdout, 'drained queue reported as something else')
        ok('a drained queue is reported as no eligible work, not as finished')

        evidence = Path(next(e['path'] for e in settled['last_verified_progress']['evidence'] if e['path'].endswith('RetainedExtrusion.json')))
        raw = evidence.read_bytes()
        evidence.write_bytes(raw + b' ')
        wait_for(lambda: report()['discovery']['verified_results'] == total - 1, 'changed evidence stayed verified', 120)
        evidence.write_bytes(raw)
        wait_for(lambda: report()['discovery']['verified_results'] == total, 'restored evidence was not reverified', 120)
        ok('changed evidence withdrew its result until it was restored')

        if args.replay_argv:
            with sqlite3.connect(next((root / 'rules/Gate').glob('*/GateHistory.sqlite3'))) as db:
                db.execute('CREATE TABLE later_evaluation (id INTEGER)')
            wait_for(lambda: report()['discovery']['verified_results'] == total - 1, 'a rule evaluated again kept its earlier result', 120)
            total -= 1
            ok('a later change to the rule gate withdrew the replay result')

        policy = read(gap)
        policy['intake']['reader']['revision'] = '0' * 40
        write(root / 'OtherReader.json', policy)
        other = json.loads(subprocess.check_output([sys.executable, '-B', str(HERE / 'GapProgress.py'), '--config',
                                                    str(root / 'OtherReader.json'), 'status'], text=True))
        require(other['discovery']['verified_results'] == 0, 'results survived a different reader')
        ok('a different reader revision keeps no earlier result')
        attempts = {k: v[2] for k, v in jobs().items()}
        stop(process, guard)
        require(read(output / 'Supervisor.json')['status'] == 'stopped' and {k: v[2] for k, v in jobs().items()} == attempts, 'stop marker was not honoured')
        ok('the stop marker ended the run')
    finally:
        if process.poll() is None:
            stop(process, guard)
    print(json.dumps({'result': 'PASS', 'passed': len(passed), 'revision': revision, 'platform': sys.platform,
                      'simulated': 'supervisor polling interval only', 'capture': 'not run; SOLIDWORKS is required',
                      'midplane_validation': 'disclosed_disjoint, not blind', 'native_acceptance': 'not_established'}, indent=2))


if __name__ == '__main__':
    main()
