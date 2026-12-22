# SPDX-License-Identifier: MIT
"""Exercise retained workers through real controller processes and copied controls."""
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
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PROGRESS = HERE / 'GapProgress.py'
WORKER = HERE / 'RetainedWorker.py'


def require(value, message):
    if not value:
        raise ValueError(message)


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n', encoding='utf-8')


def config(folder, args, controls=ROOT):
    folder.mkdir(parents=True)
    path = folder / 'config.json'
    write(path, {'selection': str(args.selection), 'ranking': str(args.ranking), 'store': str(folder / 'store'),
                 'stop_marker': str(folder / 'Stop.json'), 'timeout_seconds': 3600,
                 'workers': {'retained_controls': [sys.executable, '-B', str(WORKER), '--reader-root', str(args.reader_root),
                     '--reader-revision', args.reader_revision, '--output', str(folder / 'evidence'), '--controls-root', str(controls)]}})
    return path


def command(path, action):
    result = subprocess.run([sys.executable, '-B', str(PROGRESS), '--config', str(path), action],
                            capture_output=True, text=True, timeout=3600)
    require(result.returncode == 0, 'controller failed: ' + result.stderr[-1000:])
    return json.loads(result.stdout)


def wake(path):
    return command(path, 'wake')


def selected(report, rank):
    entries = report['blocked'] + report['running']
    if report['next_action']:
        entries.append(report['next_action'])
    if report['last_verified_progress']:
        entries.append(report['last_verified_progress'])
    return next((entry for entry in entries if entry['rank'] == rank), None)


def health(root):
    import GapExperiments
    target = root / 'automation/PairedCaptures/P03'
    target.parent.mkdir(parents=True)
    shutil.copytree(ROOT / 're/automation/PairedCaptures/P03', target)
    GapExperiments.AUTOMATION = root / 'automation'
    receipt = next(target.glob('solidworks-*/receipt.json'))
    original_receipt = json.loads(receipt.read_bytes())
    measurement = receipt.parent / original_receipt['measurements']
    original_measurement = json.loads(measurement.read_bytes())
    require(GapExperiments.RetainedControls('P03'), 'healthy retained control refused')
    for mutation in ('feature error', 'feature warning', 'missing feature health', 'save warning'):
        record = json.loads(json.dumps(original_receipt))
        measured = json.loads(json.dumps(original_measurement))
        observation = next(iter(measured['observations']['reopened_files'].values()))
        feature = next(f for f in observation['feature_tree'] if f['type'] == 'Extrusion')
        if mutation == 'feature error':
            feature['error_code'] = 42
        elif mutation == 'feature warning':
            feature['warning'] = True
        elif mutation == 'missing feature health':
            feature.pop('error_code')
        else:
            record['native_files'][0]['save_warnings'] = 1
        write(measurement, measured)
        record['measurement_receipt_sha256'] = sha256(measurement.read_bytes()).hexdigest()
        write(receipt, record)
        try:
            GapExperiments.RetainedControls('P03')
        except ValueError:
            continue
        raise ValueError(mutation + ' was accepted')
    print('health: healthy controls accepted; feature errors, warnings, missing health and save warnings refused')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--ranking', type=Path, required=True)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scenario', choices=('all', 'sequence', 'interrupt', 'tamper', 'health'), default='all')
    args = parser.parse_args()
    require(all(p.is_absolute() for p in (args.selection, args.ranking, args.reader_root, args.output)), 'paths must be absolute')
    args.output.mkdir(parents=True, exist_ok=False)
    selection = json.loads(args.selection.read_bytes())
    ranks = {d['recipe']: i for i, d in enumerate(selection['decisions']) if d['decision'] == 'retained_controls'}
    require('P03' in ranks and 'P04' in ranks and ranks['P03'] < ranks['P04'], 'selection lacks ordered P03/P04')
    p03, p04 = ranks['P03'], ranks['P04']
    if args.scenario in ('all', 'health'):
        health(args.output / 'health')
    if args.scenario in ('all', 'sequence'):
        folder = args.output / 'sequence'
        controls = folder / 'controls'
        for recipe in ('P03', 'P04'):
            relative = Path(selection['experiments'][recipe]['retained']['folder'])
            target = controls / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(ROOT / relative, target)
        cfg = config(folder / 'run', args, controls)
        first = wake(cfg)
        require(first['last_verified_progress'] and first['last_verified_progress']['rank'] == p03 and first['next_action']['rank'] == p04, 'first wake did not complete P03 then select P04')
        print('sequence wake 1: P03 completed; next P04', flush=True)
        second = wake(cfg)
        require(second['last_verified_progress'] and second['last_verified_progress']['rank'] == p04 and second['discovery']['verified_results'] == 2, 'second wake did not complete P04')
        third = wake(cfg)
        require(third['status'] == 'waiting' and third['wait'] and third['discovery']['verified_results'] == 2, 'drained controller did not wait')
        print('sequence wakes 2-3: P04 completed; wait: ' + third['wait']['condition'] + '; resume: ' + third['wait']['resume'], flush=True)
        relative = Path(selection['experiments']['P03']['retained']['folder'])
        archive = next((controls / relative).glob('*.SLDPRT'))
        with archive.open('ab') as stream:
            stream.write(b'changed after completion')
        changed = command(cfg, 'status')
        item = selected(changed, p03)
        require(item and item['state'] == 'evidence_changed' and changed['discovery']['verified_results'] == 1,
                'completion did not invalidate after a control changed')
        print('sequence: changed completed P03 control invalidates its evidence', flush=True)
    if args.scenario in ('all', 'interrupt'):
        require(sys.platform != 'win32', 'SIGKILL scenario requires POSIX')
        folder = args.output / 'interrupt'
        cfg = config(folder, args)
        with (folder / 'killed.out').open('wb') as out, (folder / 'killed.err').open('wb') as err:
            proc = subprocess.Popen([sys.executable, '-B', str(PROGRESS), '--config', str(cfg), 'wake'], stdout=out, stderr=err)
            deadline = time.monotonic() + 120
            try:
                while True:
                    logs = list((folder / 'store/gap-attempts').glob('gap-*/worker.log'))
                    if logs and '[1/' in logs[0].read_text(encoding='utf-8'):
                        break
                    require(proc.poll() is None, 'wake exited before real worker began reading')
                    require(time.monotonic() < deadline, 'worker did not begin reading within 120 seconds')
                    time.sleep(.1)
                time.sleep(.5)
                require(proc.poll() is None, 'worker finished before interruption')
                with sqlite3.connect(folder / 'store/ledger.sqlite3') as db:
                    row = db.execute("SELECT pid FROM gap_sessions WHERE phase='claimed'").fetchone()
                require(row and row[0], 'worker identity was not recorded')
                os.kill(row[0], 0)
                os.kill(proc.pid, signal.SIGKILL)
                proc.wait(timeout=10)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
        after = wake(cfg)
        held = selected(after, p03)
        require(held and held['state'] == 'waiting_evidence' and held['attempts'] == 1 and 'interrupted' in held['reason'], 'interrupted P03 was not held once')
        require(after['last_verified_progress'] and after['last_verified_progress']['rank'] == p04, 'restart did not process P04')
        final = wake(cfg)
        require(selected(final, p03)['attempts'] == 1 and final['status'] == 'waiting', 'restart duplicated the interrupted attempt')
        print('interrupt: P03 held with one attempt; restart completed P04; next wake waits without retry', flush=True)
    if args.scenario in ('all', 'tamper'):
        folder = args.output / 'tamper'
        controls = folder / 'controls'
        relative = Path(selection['experiments']['P03']['retained']['folder'])
        dest = controls / relative
        dest.parent.mkdir(parents=True)
        shutil.copytree(ROOT / relative, dest)
        archive = next(dest.glob('*.SLDPRT'))
        with archive.open('ab') as stream:
            stream.write(b'tampered')
        cfg = config(folder / 'run', args, controls)
        result = wake(cfg)
        held = selected(result, p03)
        require(held and held['state'] == 'waiting_evidence' and held['attempts'] == 1 and 'control changed or missing' in held['reason'] and result['discovery']['verified_results'] == 0, 'tampered control was not held')
        print('tamper: P03 waiting_evidence; changed archive detected; no success', flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
