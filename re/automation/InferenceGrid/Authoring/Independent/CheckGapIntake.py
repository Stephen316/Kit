# SPDX-License-Identifier: MIT
"""Disturb a real intake folder in every way a review found, with the real reader and ranking."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
import GapIntake
from GapProgress import inputs
from CheckGapProgress import write

SOURCE = ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT'


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader-root', type=Path, required=True)
    parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    folder, state, store = root / 'parts', root / 'intake', root / 'store'
    folder.mkdir()
    original = SOURCE.read_bytes()
    part = folder / 'part.SLDPRT'
    first, second = original + b'a', original + b'b'
    part.write_bytes(first)
    reserved, worker = root / 'Reserved.json', root / 'Worker.py'
    write(reserved, {'batches': {}})
    worker.write_text("import json, os, sys\nfrom hashlib import sha256\n"
                      "pin = dict(path=os.environ['GAP_SELECTION'], sha256=sha256(open(os.environ['GAP_SELECTION'], 'rb').read()).hexdigest())\n"
                      "json.dump(dict(job=os.environ['GAP_JOB'], outcome='completed', reason='recorded', evidence=[pin]), open(os.environ['GAP_RESULT'], 'w'))\n")
    revision = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
    intake = {'folder': str(folder), 'state': str(state), 'revision': revision, 'rank_arguments': ['--reserved', str(reserved)],
              'reader': {'root': str(args.reader_root), 'revision': args.reader_revision}}
    config = root / 'Gap.json'
    policy = {'intake': intake, 'store': str(store), 'stop_marker': str(root / 'Stop.json'), 'timeout_seconds': 300,
              'workers': {name: [sys.executable, '-B', str(worker)] for name in ('retained_controls', 'investigate_reader', 'repair_tool', 'identify_class',
                          'design_decision', 'missing_primitive', 'incomplete_controls', 'irrelevant_contrast', 'retry_infrastructure')}}
    write(config, policy)

    def gap(command, wait=True):
        argv = [sys.executable, '-B', str(HERE / 'GapProgress.py'), '--config', str(config), command]
        if not wait:
            return subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        run = subprocess.run(argv, capture_output=True, text=True, timeout=600)
        require(run.returncode == 0, command + ': ' + run.stderr)
        return json.loads(run.stdout)

    pointer = lambda: json.loads((state / 'Current.json').read_bytes())
    pin = lambda raw: sha256(raw).hexdigest()

    def ranked(raw):
        """The current batch must be a ranking of exactly these bytes."""
        batch = state / 'Batches' / pointer()['batch']
        ranking = json.loads((batch / 'Ranking.json').read_bytes())
        require(set(ranking['parts']) | set(ranking['unavailable']) == {pin(raw)}, 'the batch ranks other bytes')
        for row in ranking['parts'].values():
            require(all(pin(Path(p).read_bytes()) == pin(raw) for p in row['paths']), 'the ranking names a file with other bytes')
        return pointer()['batch']

    def ok(message):
        print(message, flush=True)

    require(gap('wake')['discovery']['verified_results'] == 1, 'first wake completed nothing')
    batch_first = ranked(first)
    require(not GapIntake.pending(intake), 'unchanged intake is reported as changed')
    ok('a part was read, ranked and worked on')

    stat, listing = part.stat(), GapIntake.listing(folder)
    part.write_bytes(second)
    os.utime(part, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    require(GapIntake.listing(folder) == listing and GapIntake.pending(intake), 'an edit with equal size and time stayed invisible')
    process = gap('wake', wait=False)
    copy, deadline = state / 'Parts' / (pin(second) + '.SLDPRT'), time.monotonic() + 60
    while not copy.is_file() and time.monotonic() < deadline:
        time.sleep(.005)
    part.write_bytes(first)
    require(process.wait(600) == 0, 'wake failed')
    batch_second = ranked(second)
    require(batch_second != batch_first, 'different bytes share a batch')
    ok('an edit with equal size and time was noticed, and a change during the read did not mix versions')
    gap('wake')
    require(ranked(first) == batch_first, 'restored bytes did not return to their own ranking')
    ok('restored bytes returned to their own ranking')

    write(reserved, {'batches': {}, 'note': 'changed'})
    require(GapIntake.pending(intake), 'a changed ranking input stayed invisible')
    gap('wake')
    require(ranked(first) != batch_first, 'a changed ranking input kept the old ranking')
    ok('a changed ranking input made a new ranking')

    running = threading.Event()
    def grow():
        with (folder / 'copying.SLDPRT').open('wb') as target:
            target.write(b'0' * 80_000_000)
            while not running.is_set():
                target.write(b'0' * 4096)
                target.flush()
    writer = threading.Thread(target=grow)
    writer.start()
    try:
        while not (folder / 'copying.SLDPRT').exists() or (folder / 'copying.SLDPRT').stat().st_size < 80_000_000:
            time.sleep(.05)
        report = gap('wake')
        require('copying.SLDPRT' in pointer()['held'] and report['discovery']['verified_results'] >= 1, 'an unstable file blocked other work: ' + json.dumps(pointer()))
        ranked(first)
    finally:
        running.set()
        writer.join()
    (folder / 'copying.SLDPRT').unlink()
    ok('a file that is still being copied is held by name while other work continues')

    done = {row['id'] for row in [gap('status')['last_verified_progress']]}
    worker.write_text(worker.read_text() + '# changed\n')
    require(gap('status')['discovery']['verified_results'] == 0, 'results of a changed worker stayed verified')
    require(gap('wake')['last_verified_progress']['id'] not in done, 'a changed worker reused earlier work')
    ok('a changed worker does not inherit earlier results')


    empty = store / 'gap-attempts' / inputs(config)[2][-1]['id'][:24]
    if empty.exists():
        shutil.rmtree(empty)
    empty.mkdir()
    gap('status')
    ok('an interrupted attempt folder does not break status')

    other = root / 'other'
    other.mkdir()
    (other / 'part.SLDPRT').write_bytes(second)
    policy['intake'] = dict(intake, folder=str(other))
    write(config, policy)
    gap('wake')
    ranked(second)
    ok('another folder with the same state ranks its own part')

    (other / 'part.SLDPRT').write_bytes(original + b'c')
    policy['intake'] = dict(policy['intake'], timeout_seconds=1)
    write(config, policy)
    for _ in range(2):
        report = gap('wake')
        require('second limit' in report['wait']['condition'] and report['discovery']['verified_results'] == 0, 'timeout is not named: ' + json.dumps(report['wait']))
        require('second limit' in gap('status')['wait']['condition'], 'status hides the failed intake')
        if sys.platform != 'win32':
            left = subprocess.run(['ps', '-A', '-o', 'args='], capture_output=True, text=True).stdout
            require(not any(str(state) in line for line in left.splitlines()), 'a reader survived the limit')
        summary = subprocess.run([sys.executable, '-B', str(HERE / 'PipelineStatus.py'), '--config', str(config), '--json'], capture_output=True, text=True).stdout
        require('second limit' in summary and '"verified_results": 1' not in summary, 'the pipeline summary shows results from before the failure')
    require(not GapIntake.pending(policy['intake']), 'the same failure would be retried forever')
    policy['intake']['timeout_seconds'] = 3600
    write(config, policy)
    gap('wake')
    ranked(original + b'c')
    ok('a step that passes its limit is stopped, named, tried twice, and recovers')

    (other / 'part.SLDPRT').unlink()
    for command in ('wake', 'status'):
        report = gap(command)
        require(report['discovery']['verified_results'] == 0 and not report['blocked'], command + ' kept work of a removed part')
    require(not list((state / 'Parts').iterdir()), 'copies of removed parts were kept')
    ok('removing the last part removes its results and copies')
    print(json.dumps({'result': 'PASS', 'revision': revision, 'platform': sys.platform, 'worker': 'stand-in that records its selection',
                      'native_acceptance': 'not_established'}))


if __name__ == '__main__':
    main()
