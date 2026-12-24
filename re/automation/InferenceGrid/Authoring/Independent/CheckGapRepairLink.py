# SPDX-License-Identifier: MIT
"""Check the gap-to-registry handoff in isolated processes, with a local fake only."""
import json
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from GapProgress import AUTOMATION, atomic, hash_file, job_directory, read, reported
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from RepairTickets import Publish
from TypedStops import PINNED

HERE = Path(__file__).resolve().parent
SELF = Path(__file__).resolve()
PYTHON = [sys.executable, '-B']
RECIPE = 'P03'
GAP = '0000000000000001'
LIMIT = 2
FAKE_ENV = {k: v for k, v in os.environ.items() if k.upper() in {'PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP'}}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def run(argv, refusal=None, env=None, timeout=45):
    result = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=timeout, env=env)
    if refusal is not None:
        require(result.returncode != 0 and refusal in result.stderr, result.stderr or result.stdout)
        return None
    require(result.returncode == 0, result.stderr or result.stdout)
    return result.stdout


def git(repo, *args):
    return run(['git', '-C', str(repo), *args]).strip()


def fixture(home, pinned):
    repo = AUTOMATION.parents[1]
    source = next((AUTOMATION / 'PairedCaptures' / RECIPE).glob('*/P03-solidworks-baseline-a.SLDPRT'))
    git(repo, 'ls-files', '--error-unmatch', source.relative_to(repo))
    owner = git(repo, 'rev-parse', 'HEAD')
    require(git(pinned, 'rev-parse', 'HEAD') == PINNED and not git(pinned, 'status', '--porcelain'),
            'fixture reader pin differs or is dirty')
    reader = home / 'reader'
    git(home, 'clone', '--quiet', '--shared', '--no-checkout', '--', pinned, reader)
    git(reader, 'sparse-checkout', 'set', '--cone', 'src')
    git(reader, 'checkout', '--quiet', '--detach', PINNED)
    pin = hash_file(source)
    registry = home / 'registry'
    (registry / 'Batches').mkdir(parents=True)
    archive = registry / 'Batches' / source.name
    archive.write_bytes(source.read_bytes())
    case = {'recipe': RECIPE}
    Publish(registry / 'Summary.json', {'revision': owner, 'state': 'drained'})
    Publish(registry / 'Plans' / (RECIPE + '.json'), {'recipe': RECIPE, 'kind': 'structure', 'cases': {'structure': case}})
    observations = read(source.parent / 'measurements.json')['observations']
    measurements = {'observations': {'reopened_files': {source.name: observations['reopened_files'][source.name]}}}
    Publish(registry / 'Captures' / RECIPE / 'structure.json',
            {'case': ValidateSolid(case), 'capture_tools': git(repo, 'rev-parse', 'HEAD^{tree}'),
             'measurements': measurements,
             'archives': [{'file': archive.name, 'path': str(archive), 'sha256': pin}]})
    settings = home / 'registry.json'
    Publish(settings, {'output': str(registry), 'reader': str(reader), 'reader_revision': PINNED})
    return repo, source, registry, settings, PINNED, pin


def progress(home, revision, pin, source, *, decision='repair_tool', split='training', stop=False, rule=False, worker_mode='reader', reason='fixture reader stop'):
    home.mkdir(exist_ok=True)
    ranked = dict(gap=GAP, stage='part_read', reason=reason, owner=None, blocked=1, designs=1, files=1,
                  sources={pin: {}}, usable_sources=[pin])
    ranking = home / 'ranking.json'
    selection = home / 'selection.json'
    header = dict(schema_version=1, capture_authorized=False)
    Publish(ranking, dict(header, reader_revision=revision, ranked=[ranked], parts={pin: {'paths': [str(source)], 'split': split}}))
    Publish(selection, dict(header, ranking_sha256=hash_file(ranking), experiments={},
                            decisions=[dict(ranked, capture_authorized=False, decision=decision, next='check gap', sources=[pin])]))
    config = home / 'gap.json'
    workers = {'investigate_reader': [*PYTHON, str(SELF), '--worker', worker_mode]} if decision == 'investigate_reader' else {}
    # The replay must run first to create an independently finished offline rule attempt.
    rules = {'stage:part_read': [*PYTHON, str(SELF), '--worker', 'rule']} if rule else {}
    Publish(config, dict(store=str(home / 'store'), ranking=str(ranking), selection=str(selection),
                         stop_marker=str(home / 'stop.json'), workers=workers, rule_workers=rules))
    if stop:
        (home / 'stop.json').touch()
    run(progress_argv(config, 'status'))
    return config, reported(config)[2][0]['id']


def progress_argv(config, command):
    return [*PYTHON, str(HERE / 'GapProgress.py'), '--config', str(config), command]


def link_argv(settings, repo, cfg, job, command, checkpoint=None):
    argv = [*PYTHON, str(HERE / 'GapRepairLink.py'), '--config', str(cfg),
            '--registry-config', str(settings), '--repo', str(repo), '--attempts', str(LIMIT)]
    return [*argv, *(['--checkpoint-dir', str(checkpoint)] if checkpoint else []), command, job]


def killed(argv, marker):
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
        try:
            until = time.monotonic() + 30
            while not marker.exists() and process.poll() is None and time.monotonic() < until:
                time.sleep(.05)
            require(marker.exists(), 'checkpoint not reached: ' + marker.name)
        finally:
            if process.poll() is None:
                process.kill()
            _, err = process.communicate(timeout=10)
        require(process.returncode != 0, err or 'process was not killed')


def worker(mode):
    job = os.environ['GAP_JOB']
    path = Path(os.environ['GAP_RESULT'])
    ranking = read(os.environ['GAP_RANKING'])
    ranked = ranking['ranked'][0]
    report = path.parent / 'ReaderStops.json'
    if mode == 'rule':
        report = path.parent / 'replay.json'
        atomic(report, {'gap': GAP, 'closed': [GAP]})
    else:
        gap = {k: ranked.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'field')}
        gap.update(gap_status='open', reproduced_on=ranked['usable_sources'], likely_cause={
            'status': 'hypothesis' if mode == 'reader' else 'none', 'statement': 'Synthetic reader cause',
            'evidence': ['recorded stop']},
            groups=[{'example': {'stop': {'reader_frame': {'origin': 'reader'}}}}])
        atomic(report, dict(schema_version=1, capture_authorized=False, reader_edited=False,
                            reader_revision=ranking['reader_revision'], gaps=[gap]))
    atomic(path, dict(job=job, outcome='completed', reason='synthetic offline report',
                      evidence=[{'path': str(report), 'sha256': hash_file(report)}]))


def regenerate(registry, settings):
    import sqlite3
    from RepairTickets import Tickets

    scope = dict(output=registry, tools='2' * 40, revision=read(registry / 'Summary.json')['revision'],
                 settings=read(settings))
    plans = {RECIPE: read(registry / 'Plans' / (RECIPE + '.json'))}
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE retired (role, request, status, charged, retired, recipe)')
        require(Tickets(db, scope, plans, {RECIPE: dict(status='partial', stage='read', reason='other ticket')}),
                'registry regeneration failed')
        result = read(registry / 'Repairs' / 'Classes.json')['tickets'][RECIPE]
        require(Tickets(db, scope, plans, {}), 'registry drop failed')
    require(read(registry / 'Repairs' / 'Classes.json')['tickets'] == {}, 'registry did not drop its index')
    return result


def linux_dispatch_env(home):
    if sys.platform == 'win32':
        return FAKE_ENV
    stubs = home / 'stubs'
    stubs.mkdir()
    for name in ('win32api', 'win32process', 'win32con', 'win32event', 'win32job', 'pywintypes'):
        (stubs / (name + '.py')).write_text('# Linux fixture import stub; no Windows API.\n', encoding='utf-8')
    (stubs / 'WindowsResources.py').write_text(
        'def host_resources(): return {"available_memory_bytes": 8 * 1024**3}\n', encoding='utf-8')
    (stubs / 'WindowsProcess.py').write_text("""import subprocess

class WindowsProcess:
    def __init__(self, argv, root, environment, stdout, stderr, *, stdin):
        self.process = subprocess.Popen(argv, cwd=root, env=environment, stdin=stdin, stdout=stdout, stderr=stderr)
    def wait(self, timeout):
        return self.process.wait(timeout)
    def finish(self):
        pass
    def close(self):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait()
""", encoding='utf-8')
    # Import subprocess before exposing msvcrt so its platform detection stays POSIX.
    (stubs / 'sitecustomize.py').write_text("""import fcntl
import subprocess
import sys
from types import ModuleType
import WindowsProcess
import WindowsResources

lock = ModuleType('msvcrt')
lock.LK_NBLCK = fcntl.LOCK_EX | fcntl.LOCK_NB
lock.LK_UNLCK = fcntl.LOCK_UN
lock.locking = lambda fd, mode, count: fcntl.flock(fd, mode)
sys.modules['msvcrt'] = lock
""", encoding='utf-8')
    return dict(FAKE_ENV, PYTHONPATH=str(stubs))


def fake_agent(marker):
    require('Pinned reader:' in sys.stdin.read(), 'dispatcher did not pass its reader prompt')
    baseline, = Path.cwd().parent.glob('kit-repair-*/ReaderBaseline.json')
    data = read(baseline)
    require(list(data['stages']) == [RECIPE] and len(data['files']) == 1 and data['files'].keys() == data['parameters'].keys()
            and all(row and 'error' not in row for row in data['parameters'].values()), 'baseline did not parse the tracked native part')
    with marker.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(data['stages'][RECIPE], sort_keys=True) + '\n')
    print('Fake leaves the candidate unchanged.')


def proposal(output, binding, archive):
    repairs = output / 'Repairs'
    identity = binding['id']
    evidence_path = repairs / 'Attempts' / identity / '1.ReaderEvidence.json'
    candidate = '1' * 40
    evidence = dict(ticket=identity, base=binding['reader_commit'], owner=binding['owner_commit'],
                    candidate=candidate, native_files={archive.relative_to(output).as_posix(): hash_file(archive)})
    Publish(evidence_path, evidence)
    row = dict(commit=candidate, base=binding['reader_commit'], recipes={RECIPE: identity}, model='constructed fake',
               attempt=1, reader_sha=candidate, reader_changed=True, owner_commit=binding['owner_commit'],
               measurements=1, passed=1, reader_evidence=str(evidence_path))
    return row, evidence_path, evidence


def main(home, pinned):
    repo, source, registry, settings, revision, pin = fixture(home, pinned)
    check = home / 'check'
    cfg, job = progress(home / 'gap', revision, pin, source)
    export = link_argv(settings, repo, cfg, job, 'export')
    collect = link_argv(settings, repo, cfg, job, 'collect')
    folder = job_directory(cfg.parent / 'store' / 'gap-attempts', job)
    result_path = folder / 'repair-result.json'
    expected_target = cfg.parent / 'store' / 'gap-repairs' / job[:24]
    killed(link_argv(settings, repo, cfg, job, 'export', check), check / 'ticket')
    require(not expected_target.exists() and not (registry / 'Repairs').exists(), 'interrupted export exposed a ticket')

    receipt_path = registry / 'Captures' / RECIPE / 'structure.json'
    receipt = read(receipt_path)
    archive_original = Path(receipt['archives'][0]['path'])
    unrelated = registry / 'Plans' / 'unrelated.json'
    unrelated.write_text('{"recipe":"unrelated"}', encoding='utf-8')
    extra = registry / 'Captures' / RECIPE / 'extra.json'
    Publish(extra, {'archives': [{'path': str(registry / 'Batches' / 'unused.SLDPRT')}]})
    unused = registry / 'Batches' / 'unused.SLDPRT'
    unused.write_bytes(b'not part of this gap')
    first = run(export)
    binding = json.loads(first)
    output, settings_copy = Path(binding['output']), Path(binding['registry_config'])
    require(output == expected_target and run(export) == first, 'repeat changed the binding')
    repairs = output / 'Repairs'
    ticket_path = repairs / RECIPE / 'Ticket.json'
    require({p.name for p in output.iterdir()} == {'Plans', 'Captures', 'Batches', 'Repairs', 'RegistryQualification.json'},
            'isolated output published unexpected inputs')
    copied_receipt = read(output / receipt_path.relative_to(registry))
    archive = Path(copied_receipt['archives'][0]['path'])
    require(archive == output / archive_original.relative_to(registry) and hash_file(archive) == pin
            and not (output / extra.relative_to(registry)).exists() and not (output / unused.relative_to(registry)).exists()
            and not (output / unrelated.relative_to(registry)).exists(), 'archive pin or evidence allowlist lost')
    other = regenerate(registry, settings)
    require(other != binding['id'] and run(export) == first and json.loads(run(collect))['status'] == 'repair_pending',
            'registry regeneration affected the isolated ticket')
    print('passed: atomic export, repeat, allowlist, rewritten archive, and independent Tickets regeneration', flush=True)

    marker = home / 'agent.jsonl'
    dispatch = [*PYTHON, str(AUTOMATION / 'RepairDispatch.py'), '--output', str(output), '--repo', str(repo),
                '--worktrees', str(home / 'trees'), '--registry-config', str(settings_copy), '--agents', '1',
                '--attempts', str(LIMIT), '--poll-seconds', '.1', '--once', '--agent-command',
                *PYTHON, str(SELF), '--agent', str(marker)]
    run(dispatch, env=linux_dispatch_env(home), timeout=240)
    dispatch_log = (repairs / 'Dispatch.log').read_text(encoding='utf-8')
    require(marker.is_file(), 'real agent never started:\n' + dispatch_log)
    stages = [json.loads(line) for line in marker.read_text(encoding='utf-8').splitlines()]
    require(len(stages) == LIMIT and dispatch_log.count('failed: empty repair diff') == LIMIT, dispatch_log)
    killed(link_argv(settings, repo, cfg, job, 'collect', check), check / 'result')
    require(not result_path.exists(), 'interrupted collection published a result')
    failure = json.loads(run(collect))
    require(failure['status'] == 'repair_exhausted' and failure['attempt'] == LIMIT
            and failure['reason'] == 'empty repair diff' and read(result_path) == failure, 'real exhaustion not collected')
    require(not (repairs / 'Accepted.json').exists(), 'unchanged candidate was accepted')
    print(f'passed: real dispatcher, {len(stages)} baseline replays (owner stages: {stages}), '
          f'{LIMIT} local fake starts, empty repair diff, collected {failure["status"]}, killed collect', flush=True)
    if sys.platform != 'win32':
        print('Linux fixture used scratch-only Win32 import, process, memory and lock stubs; baseline reader was not stubbed.')

    row, evidence_path, evidence = proposal(output, binding, archive)
    identity = binding['id']
    attempts_path = evidence_path.with_name('Verified.json')
    accepted_path = repairs / 'Accepted.json'
    ready_path = repairs / 'Ready.json'
    Publish(attempts_path, row)
    require(json.loads(run(collect))['repair_stage'] == 'attempt', 'attempt receipt was not collected')
    Publish(accepted_path, {identity: row})
    require(json.loads(run(collect))['repair_stage'] == 'accepted', 'accepted receipt was not collected')
    Publish(ready_path, {'repairs': {identity: row}})
    require(json.loads(run(collect))['repair_stage'] == 'ready', 'ready receipt was not collected')
    Publish(accepted_path, {'f' * 24: row})
    run(collect, 'another ticket')
    for field, value, refusal in (('recipes', {RECIPE: 'f' * 24}, 'another ticket'),
                                  ('base', 'f' * 40, 'different base revision'),
                                  ('owner_commit', 'f' * 40, 'different base revision'),
                                  ('reader_evidence', str(archive), 'another ticket or attempt')):
        Publish(accepted_path, {identity: dict(row, **{field: value})})
        run(collect, refusal)
    Publish(accepted_path, {identity: row})
    for field, value in (('ticket', 'f' * 24), ('base', 'f' * 40), ('candidate', 'f' * 40)):
        Publish(evidence_path, dict(evidence, **{field: value}))
        run(collect, 'reader evidence names a different ticket')
    Publish(evidence_path, evidence)
    for path, refusal in ((ticket_path, 'ticket is missing or changed'), (archive, 'manifest changed'),
                          (settings_copy, 'manifest changed')):
        raw = path.read_bytes()
        path.write_bytes(raw + b' ')
        run(collect, refusal)
        path.write_bytes(raw)
    rogue = output / 'Plans' / 'extra.json'
    Publish(rogue, {})
    run(collect, 'manifest changed')
    rogue.unlink()
    settings_raw = settings.read_bytes()
    Publish(settings, dict(read(settings), reader_revision='f' * 40))
    run(collect, 'configured reader pin')
    settings.write_bytes(settings_raw)
    status = json.loads(run(progress_argv(cfg, 'status')))
    require(status['counts_by_state'].get('completed', 0) == 0 and status['accepted_capabilities'] == 0
            and not (folder / 'result.json').exists(), 'proposal changed gap progress')

    progress(home / 'gap', revision, pin, source, rule=True)
    run(progress_argv(cfg, 'wake'))
    run(collect, 'already closed')
    _, new_job = progress(home / 'gap', revision, pin, source, reason='next fingerprint')
    run(collect, 'stale or missing')
    next_binding = json.loads(run(link_argv(settings, repo, cfg, new_job, 'export')))
    require(next_binding['output'] != str(output) and ticket_path.is_file() and result_path.is_file(),
            'new fingerprint overwrote history')
    print('passed: constructed proposal receipts only; wrong ticket/base/evidence, altered manifest, stale reader, closed gap, new generation')

    def refused(name, phrase, **kw):
        config, bad = progress(home / name, revision, pin, kw.pop('part', source), **kw)
        run(link_argv(settings, repo, config, bad, 'export'), phrase)
        return config, bad

    for name, checkout in (('moved', '/another/checkout/'), ('drive', 'D:\\another\\')):
        moved, moved_job = progress(home / name, revision, pin, checkout + source.relative_to(repo).as_posix())
        run(link_argv(settings, repo, moved, moved_job, 'export'))
    refused('foreign', 'redirected or not tracked', part='/another/checkout/missing.SLDPRT')
    refused('climbing', 'redirected or not tracked', part='/another/../' + source.relative_to(repo).as_posix())
    refused('split', 'reserved source', split='holdout')
    refused('named', 'reserved source', part=repo / 'canary.SLDPRT')
    refused('untracked', 'not tracked', part=repo / 'untracked.SLDPRT')
    refused('held', 'stop marker', stop=True)
    refused('decision', 'held or not', decision='reserved_evidence')
    badcfg, badjob = progress(home / 'bad-archive', revision, pin, source)
    bad = link_argv(settings, repo, badcfg, badjob, 'export')
    second = dict(file='extra.SLDPRT', path=str(unused), sha256=pin)
    Publish(receipt_path, dict(receipt, archives=[*receipt['archives'], second]))
    run(bad, 'source hash changed')
    Publish(receipt_path, dict(receipt, archives=[*receipt['archives'], dict(second, sha256=hash_file(unused))]))
    run(bad, 'outside the gap source allowlist')
    Publish(receipt_path, dict(receipt, archives=[*receipt['archives'], dict(second, file='canary.SLDPRT')]))
    run(bad, 'reserved source')
    Publish(receipt_path, receipt)
    investigation, report_job = refused('unfinished', 'finished report', decision='investigate_reader')
    run(progress_argv(investigation, 'wake'))
    investig = json.loads(run(link_argv(settings, repo, investigation, report_job, 'export')))
    require(read(Path(investig['output']) / 'Repairs' / RECIPE / 'Ticket.json')['message'] == 'Synthetic reader cause',
            'finished investigation did not export its reader cause')
    require(git(pinned, 'rev-parse', 'HEAD') == revision and not git(pinned, 'status', '--porcelain'),
            'original pin was modified')
    print('passed: source recorded in another checkout, reserved, untracked, held, every copied archive pin, and finished reader investigation; original pin unchanged')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--worker']:
        worker(sys.argv[2])
    elif sys.argv[1:2] == ['--agent']:
        fake_agent(Path(sys.argv[2]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--reader-root', type=Path, required=True)
        args = parser.parse_args()
        with TemporaryDirectory(prefix='grl-') as temporary:
            main(Path(temporary).resolve(), args.reader_root.resolve(strict=True))
