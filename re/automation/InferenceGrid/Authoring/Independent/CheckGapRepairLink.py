# SPDX-License-Identifier: MIT
"""Check the gap-to-registry handoff in isolated processes, with a local fake only."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from GapProgress import AUTOMATION, atomic, hash_file, job_directory, read, reported
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from RepairTickets import Publish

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


def run(argv, refusal=None, env=None):
    result = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=45, env=env)
    if refusal is not None:
        require(result.returncode != 0 and refusal in result.stderr, result.stderr or result.stdout)
        return None
    require(result.returncode == 0, result.stderr or result.stdout)
    return result.stdout


def git(repo, *args):
    return run(['git', '-C', str(repo), *args]).strip()


def fixture(home):
    repo = home / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q')
    source = repo / 'sample.SLDPRT'
    source.write_bytes(b'local synthetic source; never parsed\n')
    git(repo, 'add', source.name)
    git(repo, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'fixture')
    revision = git(repo, 'rev-parse', 'HEAD')
    pin = hash_file(source)
    registry = home / 'registry'
    (registry / 'Plans').mkdir(parents=True)
    (registry / 'Captures' / RECIPE).mkdir(parents=True)
    (registry / 'Batches').mkdir()
    archive = registry / 'Batches' / source.name
    archive.write_bytes(source.read_bytes())
    case = {'recipe': RECIPE}
    Publish(registry / 'Summary.json', {'revision': revision, 'state': 'drained'})
    Publish(registry / 'Plans' / (RECIPE + '.json'), {'recipe': RECIPE, 'kind': 'structure', 'cases': {'structure': case}})
    Publish(registry / 'Captures' / RECIPE / 'structure.json',
            {'case': ValidateSolid(case), 'capture_tools': git(repo, 'rev-parse', 'HEAD^{tree}'),
             'archives': [{'file': archive.name, 'path': str(archive), 'sha256': pin}]})
    settings = home / 'registry.json'
    Publish(settings, {'output': str(registry), 'reader': str(repo), 'reader_revision': revision})
    return repo, source, registry, settings, revision, pin


def progress(home, revision, pin, source, *, decision='repair_tool', split='training', stop=False, rule=False, worker_mode='reader'):
    home.mkdir()
    ranked = dict(gap=GAP, stage='part_read', reason='synthetic reader stop', owner=None, blocked=1, designs=1, files=1,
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


def pending(registry, settings):
    from argparse import Namespace
    from RepairDispatch import Pending
    from RepairReader import ReaderPin, READER_CLASS
    from RepairTickets import Identity

    tickets = Pending(registry / 'Repairs', {})
    require(len(tickets) == 1, 'dispatcher did not select one ticket')
    ticket = tickets[0]
    _, base = ReaderPin(Namespace(registry_config=settings, output=registry))
    require(ticket['recipes'] == {ticket['recipe']: ticket['id']} and ticket['class'] == READER_CLASS
            and base == ticket['reader_commit']
            and Identity({k: v for k, v in ticket.items() if k not in ('recipes', 'id')}) == ticket['id'],
            'dispatcher selected a different repair or reader pin')
    print(json.dumps(ticket))


def fake(registry, name):
    ticket = json.load(sys.stdin)
    repairs = registry / 'Repairs'
    identity = ticket['id']
    candidate = '1' * 40
    row = dict(commit=candidate, base=ticket['reader_commit'], recipes=ticket['recipes'], model='local fake',
               attempt=1, reader_sha=candidate, reader_changed=True, owner_commit=ticket['owner_commit'],
               measurements=1, passed=1)
    if name == 'attempt':
        Publish(repairs / 'Attempts' / identity / 'Verified.json', row)
    elif name == 'accepted':
        Publish(repairs / 'Accepted.json', {identity: row})
    else:
        Publish(repairs / 'Ready.json', {'reader_sha': candidate, 'repairs': {identity: row}})
    with (registry / 'fake.log').open('a', encoding='utf-8') as log:
        log.write(name + '\n')


def main(home):
    repo, source, registry, settings, revision, pin = fixture(home)
    repairs = registry / 'Repairs'
    ticket_path = repairs / RECIPE / 'Ticket.json'
    index_path = repairs / 'Classes.json'
    check = home / 'check'
    snapshots = []
    for n in range(2):
        cfg, job = progress(home / str(n), revision, pin, source)
        export = link_argv(settings, repo, cfg, job, 'export')
        collect = link_argv(settings, repo, cfg, job, 'collect')
        if n == 0:
            killed(link_argv(settings, repo, cfg, job, 'export', check), check / 'ticket')
            require(ticket_path.is_file() and not index_path.exists(), 'interrupted export exposed a pending ticket')
        first = run(export)
        binding = json.loads(first)
        require(run(export) == first, 'repeated export changed the binding')
        require(json.loads(run(collect))['status'] == 'repair_pending', 'new ticket is not pending')
        fake_command = [*PYTHON, str(SELF), '--fake-process', str(registry)]
        if n == 0 and sys.platform != 'win32':
            run([*PYTHON, str(AUTOMATION / 'RepairDispatch.py'), '--output', str(registry),
                 '--repo', str(repo), '--worktrees', str(home / 'trees'), '--registry-config', str(settings), '--once',
                 '--agent-command', *fake_command, 'attempt'], 'win32api', env=FAKE_ENV)
            require(not (registry / 'fake.log').exists(), 'dispatcher started a provider before the Windows import failed')
        selected = run([*PYTHON, str(SELF), '--pending', str(registry), str(settings)])
        folder = job_directory(cfg.parent / 'store' / 'gap-attempts', job)
        result_path = folder / 'repair-result.json'
        for stage in ('attempt', 'accepted', 'ready'):
            outcome = subprocess.run([*fake_command, stage], input=selected, text=True, encoding='utf-8',
                                     capture_output=True, timeout=30, env=FAKE_ENV)
            require(outcome.returncode == 0, outcome.stderr)
            if stage == 'attempt' and n == 0:
                killed(link_argv(settings, repo, cfg, job, 'collect', check), check / 'result')
                require(not result_path.exists(), 'interrupted collection published a result')
            result = run(collect)
            require(run(collect) == result, 'repeated collection changed the outcome')
            result_row = json.loads(result)
            require(result_row['status'] == 'repair_proposed_replay_needed' and result_row['repair_stage'] == stage,
                    'fake outcome incorrectly closed or skipped the gap')
        status = json.loads(run(progress_argv(cfg, 'status')))
        require(status['counts_by_state'].get('completed', 0) == 0 and status['accepted_capabilities'] == 0
                and not (folder / 'result.json').exists(), 'proposal changed gap progress')
        snapshots.append((ticket_path.read_bytes(), index_path.read_bytes(), result_path.read_bytes()))
        if n == 0:
            repairs.rename(home / 'first-repairs')
    require(snapshots[0] == snapshots[1], 'two fresh stores differ')
    require((registry / 'fake.log').read_text(encoding='utf-8').splitlines() == ['attempt', 'accepted', 'ready'] * 2,
            'provider traffic differs from the six expected local fake launches')
    print('passed: dispatcher pending selection, local fake outcomes, repeat, killed export and collect, deterministic stores, no closure')

    accepted = repairs / 'Accepted.json'
    raw = accepted.read_bytes()
    identity = binding['id']
    for field, value, refusal in (('recipes', {RECIPE: 'f' * 24}, 'another ticket'),
                                  ('base', 'f' * 40, 'different base revision'),
                                  ('owner_commit', 'f' * 40, 'different base revision')):
        row = json.loads(raw)
        row[identity][field] = value
        Publish(accepted, row)
        run(collect, refusal)
    accepted.write_bytes(raw)
    raw = ticket_path.read_bytes()
    ticket_path.write_bytes(raw + b' ')
    run(collect, 'missing or changed')
    ticket_path.write_bytes(raw)
    for path in (accepted, repairs / 'Ready.json', repairs / 'Attempts' / identity / 'Verified.json'):
        path.unlink()
    for count, status in ((1, 'repair_failed'), (2, 'repair_exhausted')):
        Publish(repairs / 'DispatchState.json', {identity: count})
        log = repairs / 'Dispatch.log'
        log.write_text(f'2030-01-01T00:00:00Z {identity} attempt {count} failed: synthetic stop\n', encoding='utf-8')
        result = json.loads(run(collect))
        require(result['status'] == status and result['reason'] == 'synthetic stop', 'attempt reason lost')
    (repairs / 'Dispatch.log').unlink()
    require(json.loads(run(collect))['status'] == 'repair_exhausted', 'interrupted last attempt stayed pending')
    print('passed: wrong ticket, owner and reader base, changed ticket, failed and exhausted attempt reasons')

    def refused(name, phrase, **kw):
        config, bad = progress(home / name, revision, pin, kw.pop('part', source), **kw)
        run(link_argv(settings, repo, config, bad, 'export'), phrase)
        return config, bad

    refused('split', 'reserved source', split='holdout')
    refused('named', 'reserved source', part=repo / 'canary.SLDPRT')
    untracked = repo / 'untracked.SLDPRT'
    untracked.write_bytes(source.read_bytes())
    refused('untracked', 'not tracked', part=untracked)
    untracked.unlink()
    raw = source.read_bytes()
    source.write_bytes(b'changed')
    run(export, 'source hash changed')
    source.write_bytes(raw)
    refused('held', 'stop marker', stop=True)
    refused('decision', 'held or not', decision='reserved_evidence')
    run(link_argv(settings, repo, cfg, 'gap-' + 'f' * 64, 'export'), 'stale')
    original_settings = settings.read_bytes()
    Publish(settings, {'output': str(registry), 'reader': str(repo), 'reader_revision': 'f' * 40})
    run(export, 'configured reader pin')
    settings.write_bytes(original_settings)
    plan_path = registry / 'Plans' / (RECIPE + '.json')
    plan = plan_path.read_bytes()
    plan_path.unlink()
    run(export, 'recorded recipe and complete replay plan')
    plan_path.write_bytes(plan)
    extra = registry / 'Captures' / RECIPE / 'extra.json'
    Publish(extra, {'archives': [{'file': 'canary.SLDPRT', 'path': str(registry / 'Batches' / 'canary.SLDPRT'),
                                  'sha256': pin}]})
    run(export, 'reserved source')
    extra.unlink()
    closed, closed_job = progress(home / 'closed', revision, pin, source, rule=True)
    run(progress_argv(closed, 'wake'))
    run(link_argv(settings, repo, closed, closed_job, 'export'), 'already closed')
    investigation, report_job = refused('unfinished', 'finished report', decision='investigate_reader')
    no_cause, no_cause_job = progress(home / 'no-cause', revision, pin, source, decision='investigate_reader', worker_mode='none')
    run(progress_argv(no_cause, 'wake'))
    run(link_argv(settings, repo, no_cause, no_cause_job, 'export'), 'does not name a reader cause')
    run(progress_argv(investigation, 'wake'))
    run(link_argv(settings, repo, investigation, report_job, 'export'), 'different ticket')
    repairs.rename(home / 'second-repairs')
    result = json.loads(run(link_argv(settings, repo, investigation, report_job, 'export')))
    require(result['id'] != identity and read(ticket_path)['message'] == 'Synthetic reader cause',
            'finished investigation did not export its reader cause')
    print('passed: reserved, untracked, changed, held, stale, closed, wrong pin, missing plan, missing cause and ticket conflict')
    if sys.platform != 'win32':
        print('Linux boundary: RepairDispatch --agent-command stops at the win32api import.')
    print('Real Pending and ReaderPin ran separately. Local fake receipts only; '
          'no dispatcher attempt, reader repair/replay, integration or live provider ran.')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--worker']:
        worker(sys.argv[2])
    elif sys.argv[1:2] == ['--pending']:
        pending(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1:2] == ['--fake-process']:
        fake(Path(sys.argv[2]), sys.argv[3])
    else:
        with TemporaryDirectory(prefix='grl-') as temporary:
            main(Path(temporary).resolve())
