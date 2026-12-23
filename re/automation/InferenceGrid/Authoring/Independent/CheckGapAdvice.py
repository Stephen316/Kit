# SPDX-License-Identifier: MIT
"""Exercise the offline gap-advice process, ledger and controller boundaries."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import types

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / 'GapAdvice.py'
PROGRESS = HERE / 'GapProgress.py'
sys.path.insert(0, str(HERE))
from GapAdvice import load_inputs
from GapProgress import inputs
from Processes import process_start


def require(value, reason):
    if not value:
        raise ValueError(reason)


def write(path, value):
    path.write_text(json.dumps(value, sort_keys=True) + '\n', encoding='utf-8')


def wait_for(path, process):
    deadline = time.monotonic() + 20
    while not path.exists() or path.stat().st_size == 0:
        require(process.poll() is None, 'process exited before checkpoint')
        require(time.monotonic() < deadline, 'fixture checkpoint timed out')
        time.sleep(.05)


def run(root, selection, ranking, index, mode, *, ledger=None, seconds=5, limit=4, extra=(), wait=True):
    env = dict(os.environ, GAP_SELECTION=str(selection), GAP_RANKING=str(ranking), GAP_INDEX=str(index))
    command = [sys.executable, '-B', str(SCRIPT), '--ledger', str(ledger or root / 'ledger'),
               '--fixture-mode', mode, '--seconds', str(seconds), '--limit', str(limit), *map(str, extra)]
    process = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if not wait:
        return process
    out, err = process.communicate(timeout=30)
    require(process.returncode == 0, 'adapter failed: ' + err[-500:])
    return json.loads(out)


def copy_inputs(root, original_selection, original_ranking, indices=None):
    root.mkdir(parents=True)
    selection = json.loads(original_selection.read_bytes())
    ranking = json.loads(original_ranking.read_bytes())
    if indices is not None:
        selection['decisions'] = [selection['decisions'][i] for i in indices]
        ranking['ranked'] = [ranking['ranked'][i] for i in indices]
    ranking_path, selection_path = root / 'Ranking.json', root / 'Selection.json'
    write(ranking_path, ranking)
    selection['ranking_sha256'] = sha256(ranking_path.read_bytes()).hexdigest()
    write(selection_path, selection)
    return selection_path, ranking_path


def repin(selection_path, ranking_path, selection, ranking):
    write(ranking_path, ranking)
    selection['ranking_sha256'] = sha256(ranking_path.read_bytes()).hexdigest()
    write(selection_path, selection)


def win32_stub(root, packet):
    import GapAdvice
    events = []
    failure = [False]
    class FakeWindowsProcess:
        def __init__(self, argv, cwd, environment, stdout, stderr, *, suspended, survives=False):
            require(suspended is True and survives is False, 'Windows process must start suspended and end with its starter')
            self.pid = 424242
            self.job_name = 'Local\\KitResearch-fixture'
            self.stdout = stdout
            self.packet = json.loads(environment['GAP_ADVICE_PACKET'])
            events.append('created_suspended')
        def resume(self):
            require(events == ['created_suspended', 'identified'], 'Windows resumed before identity check')
            os.write(self.stdout, json.dumps({'choice': self.packet['options'][0], 'evidence_ids': ['E0', 'E1']}).encode())
            events.append('resumed')
        def finish(self):
            events.append('finished')
            if failure[0]:
                raise OSError('stub finish failure')
            return {'exit_status': 0, 'signal': None, 'peak_memory_bytes': 0}
        def close(self):
            events.append('closed')
    def identity(pid):
        if events == ['created_suspended']:
            events.append('identified')
            return 'stub-identity'
        return None
    saved_platform = sys.platform
    old = sys.modules.get('WindowsProcess')
    sys.modules['WindowsProcess'] = types.SimpleNamespace(WindowsProcess=FakeWindowsProcess, process_start=identity)
    try:
        sys.platform = 'win32'
        result = GapAdvice.run_fixture(packet, root, 'valid', 2)
        require(result['choice'] == packet['options'][0] and events ==
                ['created_suspended', 'identified', 'resumed', 'finished', 'closed'], 'Windows boundary order differs')
        events.clear()
        failure[0] = True
        failure_dir = root / 'failure'
        failure_dir.mkdir()
        try:
            GapAdvice.run_fixture(packet, failure_dir, 'valid', 2)
        except OSError:
            pass
        else:
            raise ValueError('Windows boundary failure was hidden')
        require(events[-1] == 'closed', 'Windows job not closed after failure')
    finally:
        sys.platform = saved_platform
        if old is None:
            del sys.modules['WindowsProcess']
        else:
            sys.modules['WindowsProcess'] = old


def controller(root, original_selection, original_ranking, index, fixture=False):
    selection = json.loads(original_selection.read_bytes())
    other = next(i for i, d in enumerate(selection['decisions']) if d['decision'] == 'investigate_reader')
    selection_path, ranking_path = copy_inputs(root, original_selection, original_ranking, [index, other])
    mapping = root / 'worker.json'
    write(mapping, {'log': str(root / 'executions.txt'), 'fail': []})
    config = root / 'config.json'
    write(config, {'selection': str(selection_path), 'ranking': str(ranking_path), 'store': str(root / 'store'),
                   'stop_marker': str(root / 'stop'), 'timeout_seconds': 30,
                   'workers': {'design_decision': [sys.executable, '-B', str(SCRIPT), '--ledger', str(root / 'advice'),
                                                   *(['--fixture-mode', 'valid'] if fixture else [])],
                               'investigate_reader': [sys.executable, '-B', str(HERE / 'CheckGapProgress.py'), '--worker', str(mapping.parent)]}})
    _, _, items, _, _ = inputs(config)
    require(items[0]['decision'] == 'design_decision', 'unexpected first controller item')
    for turn in range(2):
        completed = subprocess.run([sys.executable, '-B', str(PROGRESS), '--config', str(config), 'wake'],
                                   capture_output=True, text=True, timeout=45, check=True)
        report = json.loads(completed.stdout)
        if turn == 0:
            require(any(x['decision'] == 'design_decision' and x['state'] == 'waiting_evidence' for x in report['blocked']),
                    'unavailable advice did not hold only its own gap')
            require(report['next_action']['decision'] == 'investigate_reader', 'deterministic work did not continue')
        else:
            require(report['discovery']['verified_results'] == 1, 'subsequent deterministic work did not complete')
    if fixture:
        outcomes = list((root / 'advice').rglob('Outcome.json'))
        require(len(outcomes) == 1 and json.loads(outcomes[0].read_bytes())['status'] == 'proposal',
                'fixture proposal not recorded')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--ranking', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    original = json.loads(args.selection.read_bytes())
    index = next(i for i, d in enumerate(original['decisions']) if d['decision'] == 'design_decision')
    selection, ranking = copy_inputs(root / 'inputs', args.selection, args.ranking)
    packet, _ = load_inputs(selection, ranking, index)
    passed = []
    disabled = run(root / 'disabled', selection, ranking, index, 'disabled')
    require(disabled['status'] == 'disabled' and len(disabled['missing_prerequisites']) == 4
            and not (root / 'disabled').exists(), 'live call did not fail closed')
    passed.append('live disabled with prerequisites')
    for mode, expected in [('valid', 'proposal'), ('abstain', 'abstained'), ('malformed', 'unavailable'),
                           ('extra', 'unavailable'), ('unlisted', 'unavailable'), ('uncited', 'unavailable'),
                           ('nonexistent', 'unavailable'), ('miscited', 'unavailable'),
                           ('unavailable', 'unavailable'), ('oversized', 'unavailable')]:
        result = run(root / mode, selection, ranking, index, mode)
        require(result['status'] == expected and (mode == 'valid' or result['proposal'] is None), mode + ' outcome differs')
        passed.append(mode)
    repeated = run(root / 'valid', selection, ranking, index, 'contradictory')
    require(repeated['proposal']['choice'] == packet['options'][0]
            and len(list((root / 'valid' / 'ledger').rglob('Request.json'))) == 1, 'duplicate packet recharged or changed')
    passed.append('contradictory repeat reuses one decision')
    marker = root / 'child-pid'
    result = run(root / 'timeout', selection, ranking, index, 'timeout', seconds=1, extra=('--marker', marker))
    require(result['status'] == 'unavailable' and marker.exists(), 'timeout not observed')
    pid = int(marker.read_text())
    deadline = time.monotonic() + 10
    while process_start(pid, live=True) and time.monotonic() < deadline:
        time.sleep(.05)
    require(not process_start(pid, live=True), 'timed-out descendant remains live')
    passed.append('timeout kills fixture process tree')
    stale_sel, stale_rank = copy_inputs(root / 'stale-input', args.selection, args.ranking)
    marker = root / 'stale-ready'
    process = run(root / 'stale', stale_sel, stale_rank, index, 'wait', extra=('--marker', marker), wait=False)
    wait_for(marker, process)
    with stale_rank.open('ab') as target:
        target.write(b' ')
    out, err = process.communicate(timeout=20)
    require(process.returncode == 0 and json.loads(out)['status'] == 'stale', 'stale result was not held: ' + err)
    passed.append('stale packet held')
    if sys.platform != 'win32':
        checkpoint = root / 'crash-child-pid'
        process = run(root / 'crash', selection, ranking, index, 'timeout', seconds=20,
                      extra=('--marker', checkpoint), wait=False)
        wait_for(checkpoint, process)
        child = int(checkpoint.read_text())
        os.kill(process.pid, signal.SIGKILL)
        process.communicate(timeout=10)
        result = run(root / 'crash', selection, ranking, index, 'valid', seconds=1)
        require(result['status'] == 'interrupted' and len(list((root / 'crash' / 'ledger').rglob('Request.json'))) == 1,
                'interrupted reservation recharged')
        require(not process_start(child, live=True), 'interrupted provider descendant remains live')
        passed.append('SIGKILL reservation recovers process tree without recharge')
    second_sel, second_rank = copy_inputs(root / 'different', args.selection, args.ranking)
    s, r = json.loads(second_sel.read_bytes()), json.loads(second_rank.read_bytes())
    s['decisions'][index]['usable_sources'].pop()
    r['ranked'][index]['usable_sources'].pop()
    repin(second_sel, second_rank, s, r)
    budget = root / 'budget'
    run(root, selection, ranking, index, 'valid', ledger=budget, limit=1)
    env = dict(os.environ, GAP_SELECTION=str(second_sel), GAP_RANKING=str(second_rank), GAP_INDEX=str(index))
    denied = subprocess.run([sys.executable, '-B', str(SCRIPT), '--ledger', str(budget), '--fixture-mode', 'valid', '--limit', '1'],
                            env=env, capture_output=True, text=True, timeout=20)
    require(denied.returncode != 0 and 'exhausted' in denied.stderr
            and len(list(budget.rglob('Request.json'))) == 1, 'budget limit did not hold')
    passed.append('exhausted budget')
    if os.name == 'posix':
        public = root / 'public-ledger'
        public.mkdir(mode=0o755)
        os.chmod(public, 0o755)
        env = dict(os.environ, GAP_SELECTION=str(selection), GAP_RANKING=str(ranking), GAP_INDEX=str(index))
        refused = subprocess.run([sys.executable, '-B', str(SCRIPT), '--ledger', str(public), '--fixture-mode', 'valid'],
                                 env=env, capture_output=True, text=True, timeout=20)
        require(refused.returncode != 0 and 'owner-private' in refused.stderr, 'public ledger was accepted')
        passed.append('public ledger refused')
    reserved_sel, reserved_rank = copy_inputs(root / 'reserved', args.selection, args.ranking)
    s, r = json.loads(reserved_sel.read_bytes()), json.loads(reserved_rank.read_bytes())
    candidate = next(x for x in s['decisions'][index]['sources'] if r['parts'][x]['split'] in ('holdout', 'quarantine'))
    s['decisions'][index]['usable_sources'].append(candidate)
    r['ranked'][index]['usable_sources'].append(candidate)
    repin(reserved_sel, reserved_rank, s, r)
    try:
        load_inputs(reserved_sel, reserved_rank, index)
    except ValueError:
        pass
    else:
        raise ValueError('reserved source was accepted')
    passed.append('reserved source refused')
    s, r = json.loads(selection.read_bytes()), json.loads(ranking.read_bytes())
    s['decisions'][index]['recipes'][0] = 'P05'
    write(reserved_sel, s)
    try:
        load_inputs(reserved_sel, ranking, index)
    except ValueError:
        pass
    else:
        raise ValueError('reserved recipe was accepted')
    passed.append('reserved recipe refused')
    if sys.platform != 'win32':
        stub_dir = root / 'windows-stub'
        stub_dir.mkdir()
        win32_stub(stub_dir, packet)
        passed.append('Windows launch boundary stubbed on Linux')
    controller(root / 'controller', args.selection, args.ranking, index)
    passed.append('controller continues deterministic work while advice disabled')
    controller(root / 'controller-fixture', args.selection, args.ranking, index, fixture=True)
    passed.append('fixture proposal remains waiting evidence in controller')
    print(json.dumps({'passed': passed, 'platform': sys.platform, 'live_provider_calls': 0,
                      'native_acceptance': 'not_established'}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
