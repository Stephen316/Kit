# SPDX-License-Identifier: MIT
"""Link one gap to a recorded registry reader repair without running or closing it."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

from GapProgress import (Ledger, RULE, checkpoint, hash_file, intact, job_directory,
                         read, reported)
from RepairReader import NATIVE, READER_CLASS, ReaderPin
from RepairTickets import Identity, Publish, Read
from RepairVerification import Git, Sha
from Supervisor import Busy, lock
from TypedStops import excluded, reservations

ROOT = Path(__file__).resolve().parents[4]
LABEL = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]*')
FORBIDDEN = re.compile(r'holdout|hidden|canary|reserved|quarantine|revol|(?<![a-z0-9])(?:v8|p05)(?![a-z0-9])', re.I)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def safe(source, pin, reserved):
    require(pin not in reserved['hashes'] and not FORBIDDEN.search(str(source))
            and not excluded(source, reserved), 'reserved source')


def originals(repo, ranking, item, reserved):
    hashes = item['identity']['sources']
    require(hashes, 'gap has no recorded sources')
    for pin in hashes:
        part = ranking['parts'].get(pin, {})
        require(part.get('split') not in ('holdout', 'quarantine', 'reserved')
                and not part.get('reserved') and pin not in reserved['hashes'], 'reserved source')
        paths = part.get('paths') or []
        require(paths, 'gap source lacks a tracked path')
        for name in paths:
            raw = str(name).replace('\\', '/')
            safe(raw, pin, reserved)
            prefix = '/tmp/hoplite/workspace/'
            local = repo / raw.removeprefix(prefix) if raw.startswith(prefix) else repo / raw
            path = local.resolve(strict=True) if local.exists() else local.resolve()
            safe(path, pin, reserved)
            require(path == local and path.is_relative_to(repo) and path.suffix.lower() == '.sldprt',
                    'source is redirected or not tracked in the source checkout')
            result = Git(repo, 'ls-files', '--error-unmatch', '--', ':(literal)' + path.relative_to(repo).as_posix(), check=False)
            require(result.returncode == 0, 'source is not tracked: ' + path.name)
            require(path.is_file() and hash_file(path) == pin, 'source hash changed or file is missing: ' + path.name)


def ledger_result(ledger, row, reserved):
    require(row['result'], 'gap job has no finished report')
    ledger.verify_object(row['result'])
    result = read(ledger.objects.path(row['result']))
    for entry in result['evidence']:
        path = Path(entry['path'])
        if path.suffix.lower() in NATIVE:
            safe(path, entry['sha256'], reserved)
            safe(path.resolve(), entry['sha256'], reserved)
    require(intact(ledger, row), 'gap report evidence is stale or changed')
    return result


def reader_cause(ledger, row, item, ranked, reserved):
    require(row['state'] == 'completed', 'investigate_reader requires a finished report naming a reader cause')
    result = ledger_result(ledger, row, reserved)
    reports = [e for e in result['evidence'] if Path(e['path']).name == 'ReaderStops.json']
    require(len(reports) == 1, 'finished report does not name a reader cause')
    report = read(reports[0]['path'])
    require(report.get('schema_version') == 1 and report.get('reader_revision') == item['pins']['reader_revision']
            and report.get('reader_edited') is False and report.get('capture_authorized') is False,
            'investigation report differs from the pinned offline reader')
    matches = [g for g in report['gaps'] if all(g.get(k) == ranked.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'field'))]
    require(len(matches) == 1, 'investigation report names another gap')
    gap = matches[0]
    cause = gap['likely_cause']
    hits = set(gap['reproduced_on'])
    frames = []
    for group in gap['groups']:
        example = group['example']
        frames += [(example.get('stop') or {}).get('reader_frame'), (example.get('finding') or {}).get('emitted_by')]
        frames += [row['built_by'] for row in example.get('document', [])]
    reader_origin = any(isinstance(frame, dict) and frame.get('origin') == 'reader' for frame in frames)
    require(gap.get('gap_status') == 'open' and hits and hits <= set(ranked['usable_sources'])
            and cause.get('status') == 'hypothesis' and isinstance(cause.get('statement'), str)
            and cause['statement'].strip() and cause.get('evidence') and reader_origin,
            'finished report does not name a reader cause reproduced on a gap source')
    return cause['statement'], reports[0]['sha256'], hits


def registry_file(output, path):
    require(path == path.resolve(strict=True) and path.is_relative_to(output) and path.is_file(),
            'missing or redirected registry evidence')
    return path


def registry_recipe(output, item, hits, reserved):
    from CaptureTools.Catalogue.Recipes.FixedChamferRegistry import KChamferStudyPairs
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

    # Freeze reads every capture receipt, not just the ticket recipe.
    captures = {}
    archives = set()
    for path in sorted((output / 'Captures').glob('*/*.json')):
        receipt = read(registry_file(output, path))
        pins = set()
        for archive in receipt.get('archives', []):
            source = Path(archive['path'])
            pin = archive['sha256']
            if source.suffix.lower() in NATIVE:
                safe(source, pin, reserved)
                safe(archive['file'], pin, reserved)
            registry_file(output, source)
            archives.add(source)
            pins.add(pin)
            if pin in hits:
                require(hash_file(source) == pin, 'recorded registry source hash changed')
        captures[(path.parent.name, path.stem)] = (path, receipt, pins)
    for path in (output / 'Batches').rglob('*'):
        if path.suffix.lower() in NATIVE and path.is_file():
            safe(path, None, reserved)
            require(path in archives, 'registry contains a native archive without a recorded receipt')
    choices = []
    for path in sorted((output / 'Plans').glob('*.json')):
        recipe = path.stem
        if (item['recipe'] and recipe != item['recipe']) or not any(
                pins & hits for (r, _), (_, _, pins) in captures.items() if r == recipe):
            continue
        require(LABEL.fullmatch(recipe) and not FORBIDDEN.search(recipe), 'reserved or invalid registry recipe')
        require(recipe not in KChamferStudyPairs, 'matching recipe is excluded from registry reader replay')
        plan = read(registry_file(output, path))
        cases = plan.get('cases')
        require(plan.get('recipe') == recipe and 'error' not in plan and isinstance(cases, dict) and cases,
                'matching registry recipe has no recorded replay plan')
        receipts = {}
        tools = set()
        primary = None
        for role, case in sorted(cases.items()):
            require(LABEL.fullmatch(role) and case.get('recipe') == recipe and (recipe, role) in captures,
                    'matching registry recipe lacks a recorded capture role')
            receipt_path, receipt, pins = captures[recipe, role]
            require(receipt.get('case') == ValidateSolid(case) and pins and 'native_rejection' not in receipt,
                    'recorded capture does not match the replay case')
            tools.add(Sha(receipt['capture_tools']))
            receipts[role] = hash_file(receipt_path)
            if primary is None and pins & hits:
                primary = role
        require(primary is not None and len(tools) == 1, 'replay roles do not match the source or capture tools')
        choices.append((recipe, cases, captures[recipe, primary][1]['case'], primary,
                        tools.pop(), hash_file(path), receipts))
    require(len(choices) == 1, 'registry needs exactly one recorded recipe and complete replay plan matching a gap source')
    return choices[0]


def export(args, output, ledger, item, all_items, paths, pins, reserved):
    job = item['id']
    require(not paths['stop_marker'].exists(), 'gap is held by the stop marker')
    current_item = ledger.db.execute('SELECT snapshot FROM gap_items WHERE id=?', (job,)).fetchone()
    require(current_item and current_item['snapshot'] == item['snapshot'], 'gap snapshot is stale in this store')
    row = ledger.db.execute('SELECT * FROM jobs WHERE id=?', (job,)).fetchone()
    require(row and row['state'] in ('queued', 'completed'), 'gap is held, running or not initialized')
    for rule in all_items:
        if rule['gap'] == item['gap'] and rule['decision'] == RULE:
            replay = ledger.db.execute("SELECT * FROM jobs WHERE id=? AND state='completed'", (rule['id'],)).fetchone()
            if replay and ledger_result(ledger, replay, reserved)['outcome'] == 'completed':
                raise ValueError('gap already closed by its original-part replay')
    ranking = read(paths['ranking'])
    ranked = ranking['ranked'][item['rank']]
    require(set(ranked['usable_sources']) == set(item['identity']['sources']), 'gap contains reserved or unusable sources')
    originals(args.repo, ranking, item, reserved)
    args.output = output
    reader, revision = ReaderPin(args)
    require(revision == item['pins']['reader_revision'] and Git(reader, 'rev-parse', 'HEAD').stdout.strip() == revision
            and not Git(reader, '--no-optional-locks', 'status', '--porcelain').stdout,
            'gap or checkout differs from the configured reader pin')
    summary = read(registry_file(output, output / 'Summary.json'))
    require(summary.get('state') in ('stopped', 'drained'), 'registry snapshot is not stopped or drained')
    owner = Sha(summary['revision'])
    require(Git(args.repo, 'cat-file', '-t', owner, check=False).stdout.strip() == 'commit',
            'registry owner revision is not a recorded local commit')
    message, report, hits = ranked['reason'], None, set(ranked['usable_sources'])
    if item['decision'] == 'investigate_reader':
        message, report, hits = reader_cause(ledger, row, item, ranked, reserved)
    elif row['state'] == 'completed':
        ledger_result(ledger, row, reserved)
    recipe, cases, case, role, tools, plan, receipts = registry_recipe(output, item, hits, reserved)
    ticket = dict(recipe=recipe, case=case, cases=cases, stage='read', native_stage=None,
                  status='rejected' if item['decision'] == 'repair_tool' else 'partial', message=message, traceback=None,
                  receipt=f'Captures/{recipe}/{role}.json', native_receipt=None, measurements=None,
                  checker_output=None, retired_attempts=[], capture_tools=tools, owner_commit=owner,
                  reader_commit=revision, member=None, **{'class': READER_CLASS},
                  gap=dict(id=item['gap'], job=job, fingerprint=job[4:], source_hashes=sorted(item['identity']['sources']),
                           investigation_sha256=report),
                  registry=dict(plan_sha256=plan, receipts=receipts))
    ticket['id'] = Identity(ticket)
    repairs = output / 'Repairs'
    path = repairs / recipe / 'Ticket.json'
    index_path = repairs / 'Classes.json'
    index = Read(index_path, {'tickets': {}, 'classes': [], 'owner_holds': {}})
    current = index['tickets'].get(recipe)
    require(recipe not in index.get('owner_holds', {}), 'registry recipe is held by its owner')
    require(current in (None, ticket['id']), 'registry already indexes a different ticket for this recipe')
    data = ticket_bytes(ticket)
    require(not path.exists() or path.read_bytes() == data, 'registry already has a different or changed ticket')
    require(all(hash_file(paths[k]) == pins[k] for k in ('ranking', 'selection'))
            and not paths['stop_marker'].exists(), 'gap snapshot changed before export')
    folder = job_directory(paths['store'] / 'gap-attempts', job, create=True)
    binding = {'id': ticket['id'], 'recipe': recipe, 'reader_commit': revision, 'owner_commit': owner,
               'ticket_sha256': sha256(data).hexdigest()}
    binding_path = folder / 'repair-ticket.json'
    require(not binding_path.exists() or read(binding_path) == binding, 'gap already exported a different ticket')
    Publish(binding_path, binding)
    Publish(path, ticket)
    checkpoint(args.checkpoint_dir, 'ticket')
    if current is None:
        index['tickets'][recipe] = ticket['id']
        Publish(index_path, index)
    return binding


def ticket_bytes(ticket):
    return (json.dumps(ticket, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def repair_outcome(repairs, binding, attempts, idle):
    identity, recipe = binding['id'], binding['recipe']
    rows = [
        ('attempt', Read(repairs / 'Attempts' / identity / 'Verified.json')),
        ('accepted', Read(repairs / 'Accepted.json', {}).get(identity)),
        ('ready', Read(repairs / 'Ready.json', {}).get('repairs', {}).get(identity)),
    ]
    proposal = None
    for state, row in rows:
        if row is None:
            continue
        require(row.get('recipes') == {recipe: identity} and row.get('ticket', identity) == identity,
                'repair outcome belongs to another ticket')
        require(row.get('base') == binding['reader_commit'] and row.get('owner_commit') == binding['owner_commit'],
                'repair outcome has a different base revision')
        candidate = Sha(row['commit'])
        require(row.get('reader_sha') == candidate and (proposal is None or proposal['candidate'] == candidate),
                'repair outcomes disagree about the reader candidate')
        proposal = dict(status='repair_proposed_replay_needed', repair_stage=state, candidate=candidate,
                        reason='repair proposed; replay the original gap sources')
    if proposal:
        return proposal
    count = Read(repairs / 'DispatchState.json', {}).get(identity, 0)
    require(type(count) is int and count >= 0, 'invalid dispatcher attempt count')
    log = repairs / 'Dispatch.log'
    if count and log.exists():
        entries = re.split(r'(?m)^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ ', log.read_text(encoding='utf-8'))
        prefix = f'{identity} attempt {count} '
        entry = next((entry[len(prefix):] for entry in reversed(entries) if entry.startswith(prefix)), '')
        if entry.startswith('failed: '):
            return dict(status='repair_exhausted' if count >= attempts else 'repair_failed', attempt=count,
                        reason=entry.removeprefix('failed: ').strip() or 'dispatcher reported an attempt failure')
    if idle and count >= attempts:
        return dict(status='repair_exhausted', attempt=count,
                    reason='dispatcher is stopped with no attempts left and no finished attempt receipt')
    return dict(status='repair_pending', reason='dispatcher has not recorded a finished outcome')


def collect(args, output, store):
    folder = job_directory(store / 'gap-attempts', args.job)
    binding = Read(folder / 'repair-ticket.json')
    require(binding is not None, 'gap has no exported repair ticket')
    identity, recipe = binding['id'], binding['recipe']
    require(re.fullmatch(r'[a-f0-9]{24}', identity) and LABEL.fullmatch(recipe), 'invalid repair binding')
    repairs = output / 'Repairs'
    path = repairs / recipe / 'Ticket.json'
    require(path.is_file() and hash_file(path) == binding['ticket_sha256'], 'exported repair ticket is missing or changed')
    ticket = read(path)
    require(ticket['id'] == identity == Identity({k: v for k, v in ticket.items() if k != 'id'})
            and ticket['gap']['job'] == args.job
            and ticket['reader_commit'] == binding['reader_commit'] and ticket['owner_commit'] == binding['owner_commit']
            and Read(repairs / 'Classes.json', {}).get('tickets', {}).get(recipe) == identity,
            'different ticket, base revision or registry index')
    try:
        dispatch = lock(repairs / 'Dispatch.lock')
    except Busy:
        dispatch = None
    try:
        result = repair_outcome(repairs, binding, args.attempts, idle=dispatch is not None)
    finally:
        if dispatch is not None:
            os.close(dispatch)
    result.update(job=args.job, gap=ticket['gap']['id'], ticket=identity, ticket_sha256=binding['ticket_sha256'],
                  base=binding['reader_commit'], source_hashes=ticket['gap']['source_hashes'],
                  native_acceptance='not_established')
    if result['status'] != 'repair_pending':
        checkpoint(args.checkpoint_dir, 'result')
        require(hash_file(path) == binding['ticket_sha256'], 'exported repair ticket changed during collection')
        Publish(folder / 'repair-result.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--registry-config', type=Path, required=True)
    parser.add_argument('--repo', type=Path, default=ROOT)
    parser.add_argument('--attempts', type=int, help='same attempt limit as the dispatcher (default: 2)', default=2)
    parser.add_argument('--checkpoint-dir', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('command', choices=('export', 'collect'))
    parser.add_argument('job')
    args = parser.parse_args()
    try:
        require(re.fullmatch(r'gap-[0-9a-f]{64}', args.job) and args.attempts > 0, 'invalid job id or attempt limit')
        registry = read(args.registry_config)
        output = Path(registry['output']).resolve(strict=True)
        args.repo = args.repo.resolve(strict=True)
        store = Path(read(args.config)['store']).resolve(strict=True)
        repairs = output / 'Repairs'
        repairs.mkdir(exist_ok=True)
        fd = lock(repairs / 'GapLink.lock')
        try:
            if args.command == 'collect':
                result = collect(args, output, store)
            else:
                _, paths, items, pins, _ = reported(args.config)
                item = next((i for i in items if i['id'] == args.job), None)
                require(item is not None and paths['store'] == store, 'gap job is stale or missing from the current ranking')
                require(item['decision'] in ('repair_tool', 'investigate_reader'), 'gap is held or not a reader repair decision')
                dispatch = lock(repairs / 'Dispatch.lock')
                try:
                    with Ledger(store) as ledger:
                        result = export(args, output, ledger, item, items, paths, pins, reservations())
                finally:
                    os.close(dispatch)
        finally:
            os.close(fd)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Busy, OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error, subprocess.SubprocessError) as error:
        print('gap repair link refused: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
