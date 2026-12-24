# SPDX-License-Identifier: MIT
"""Link one gap to a recorded registry reader repair without running or closing it."""
import argparse
from argparse import Namespace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time

from GapProgress import (Ledger, RULE, checkpoint, hash_file, intact, job_directory,
                         read, reported)
from Records import digest
from RepairReader import NATIVE, READER_CLASS, ReaderPin
from RepairTickets import Identity, Publish, Read
from RepairVerification import Git, Sha
from Supervisor import Busy, lock
from TypedStops import excluded, reservations

ROOT = Path(__file__).resolve().parents[5]
LABEL = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]*')
FORBIDDEN = re.compile(r'holdout|hidden|canary|reserved|quarantine|revol|(?<![a-z0-9])(?:v8|p05)(?![a-z0-9])', re.I)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def safe(source, pin, reserved):
    require(pin not in reserved['hashes'] and not FORBIDDEN.search(str(source))
            and not excluded(source, reserved), 'reserved source')


def checkout_copy(repo, raw):
    """Map a path recorded in any checkout to this one; the caller still checks tracking and hash."""
    recorded = repo / raw
    if recorded.is_relative_to(repo) and recorded.exists():
        return recorded
    parts = [part for part in raw.split('/') if part]
    require('..' not in parts, 'source is redirected or not tracked in the source checkout')
    return next((path for path in (repo.joinpath(*parts[i:]) for i in range(1, len(parts))) if path.is_file()), recorded)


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
            local = checkout_copy(repo, raw)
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


def registry_recipe(output, item, hits):
    from CaptureTools.Catalogue.Recipes.FixedChamferRegistry import KChamferStudyPairs
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid

    choices = []
    for path in sorted((output / 'Plans').glob('*.json')):
        recipe = path.stem
        if item['recipe'] and recipe != item['recipe']:
            continue
        if not LABEL.fullmatch(recipe) or FORBIDDEN.search(recipe) or recipe in KChamferStudyPairs:
            continue
        raw = registry_file(output, path).read_bytes()
        plan = json.loads(raw)
        cases = plan.get('cases')
        if plan.get('recipe') != recipe or 'error' in plan or not isinstance(cases, dict) or not cases:
            continue
        receipts = {}
        primary = None
        for role, case in sorted(cases.items()):
            if not LABEL.fullmatch(role) or case.get('recipe') != recipe:
                break
            receipt_path = output / 'Captures' / recipe / (role + '.json')
            if not receipt_path.is_file():
                break
            data = registry_file(output, receipt_path).read_bytes()
            receipt = json.loads(data)
            receipts[receipt_path.relative_to(output)] = receipt
            if primary is None and any(a['sha256'] in hits for a in receipt.get('archives', [])):
                primary = role
        else:
            if primary is not None:
                tools = {Sha(r['capture_tools']) for r in receipts.values()}
                require(len(tools) == 1 and all(
                    r.get('case') == ValidateSolid(cases[p.stem]) and r.get('archives') and 'native_rejection' not in r
                    for p, r in receipts.items()), 'recorded capture does not match the replay cases or tools')
                choices.append((path.relative_to(output), raw, cases, primary, tools.pop(), receipts))
    require(len(choices) == 1, 'registry needs exactly one recorded recipe and complete replay plan matching a gap source')
    return choices[0]


def copy_evidence(source, stage, target, receipts, allowed, reserved):
    copied = {}
    for path, receipt in receipts.items():
        names = set()
        for archive in receipt['archives']:
            origin = Path(archive['path'])
            name, pin = archive['file'], archive['sha256']
            safe(origin, pin, reserved)
            safe(name, pin, reserved)
            require(name not in names and name == Path(name).name and Path(name).suffix.lower() in NATIVE
                    and origin.suffix.lower() in NATIVE and origin.is_relative_to(source / 'Batches'),
                    'archive is not a unique native file in registry Batches')
            names.add(name)
            require(pin in allowed, 'archive digest is outside the gap source allowlist')
            relative = registry_file(source, origin).relative_to(source)
            if relative not in copied:
                data = origin.read_bytes()
                copied[relative] = sha256(data).hexdigest()
                (stage / relative).parent.mkdir(parents=True, exist_ok=True)
                (stage / relative).write_bytes(data)
            require(copied[relative] == pin, 'recorded registry source hash changed')
            archive['path'] = str(target / relative)
        receipt.pop('repair_evidence', None)
        Publish(stage / path, receipt)


DISPATCH_FILES = {'Accepted.json', 'Ready.json', 'DispatchState.json', 'Dispatch.log',
                  'Dispatch.lock', 'DispatchFailures.jsonl', 'ProviderRetry.json', 'Integrate.lock'}


def manifest(output, identity):
    # Only known dispatcher and integration outputs may change after publication.
    require(output.is_dir() and output.resolve(strict=True) == output, 'missing or redirected repair output')
    entries = {}
    for path in sorted(output.rglob('*')):
        require(path.resolve(strict=True) == path, 'redirected isolated repair file')
        relative = path.relative_to(output)
        parts = relative.parts
        if parts[0] == 'Repairs' and (
            (len(parts) == 2 and parts[1] in DISPATCH_FILES and path.is_file())
            or (parts in (('Repairs', 'Attempts'), ('Repairs', 'Attempts', identity)) and path.is_dir())
            or (len(parts) == 4 and parts[1:3] == ('Attempts', identity) and path.is_file()
                and re.fullmatch(r'Verified[.]json|[1-9][0-9]*[.](?:log|ReaderEvidence[.]json)', parts[3]))
        ):
            continue
        require(path.is_file() or path.is_dir(), 'invalid isolated repair entry')
        entries[relative.as_posix()] = None if path.is_dir() else hash_file(path)
    return entries


def current_gap(ledger, item, all_items, paths, reserved):
    require(not paths['stop_marker'].exists(), 'gap is held by the stop marker')
    job = item['id']
    current_item = ledger.db.execute('SELECT snapshot FROM gap_items WHERE id=?', (job,)).fetchone()
    require(current_item and current_item['snapshot'] == item['snapshot'], 'gap snapshot is stale in this store')
    row = ledger.db.execute('SELECT * FROM jobs WHERE id=?', (job,)).fetchone()
    require(row and row['state'] in ('queued', 'completed'), 'gap is held, running or not initialized')
    for rule in all_items:
        if rule['gap'] == item['gap'] and rule['decision'] == RULE:
            replay = ledger.db.execute("SELECT * FROM jobs WHERE id=? AND state='completed'", (rule['id'],)).fetchone()
            if replay and ledger_result(ledger, replay, reserved)['outcome'] == 'completed':
                raise ValueError('gap already closed by its original-part replay')
    return row


def pin(config, output):
    return ReaderPin(Namespace(registry_config=config, output=output))


def current_pin(args, output, item):
    reader, revision = pin(args.registry_config, output)
    require(revision == item['pins']['reader_revision'] and Git(reader, 'rev-parse', 'HEAD').stdout.strip() == revision
            and not Git(reader, '--no-optional-locks', 'status', '--porcelain').stdout,
            'gap or checkout differs from the configured reader pin')
    return reader, revision


def export(args, output, target, folder, ledger, item, all_items, paths, pins, reserved):
    row = current_gap(ledger, item, all_items, paths, reserved)
    reader, revision = current_pin(args, output, item)
    binding_path = folder / 'repair-ticket.json'
    previous = Read(binding_path)
    if target.exists():
        require(previous is not None, 'isolated repair output has no binding')
        bound_ticket(target, previous, item, reader, revision)
        return previous
    job = item['id']
    ranking = read(paths['ranking'])
    ranked = ranking['ranked'][item['rank']]
    require(set(ranked['usable_sources']) == set(item['identity']['sources']), 'gap contains reserved or unusable sources')
    originals(args.repo, ranking, item, reserved)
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
    plan, raw, cases, role, tools, receipts = registry_recipe(output, item, hits)
    recipe = plan.stem
    require(recipe not in Read(output / 'Repairs' / 'Classes.json', {}).get('owner_holds', {}),
            'registry recipe is held by its owner')
    receipt = Path('Captures') / recipe / (role + '.json')
    ticket = dict(recipe=recipe, case=receipts[receipt]['case'], cases=cases, stage='read', native_stage=None,
                  status='rejected' if item['decision'] == 'repair_tool' else 'partial', message=message, traceback=None,
                  receipt=receipt.as_posix(), native_receipt=None, measurements=None,
                  checker_output=None, retired_attempts=[], capture_tools=tools, owner_commit=owner,
                  reader_commit=revision, member=None, **{'class': READER_CLASS},
                  gap=dict(id=item['gap'], job=job, fingerprint=job[4:], source_hashes=sorted(item['identity']['sources']),
                           investigation_sha256=report))
    target.parent.mkdir(parents=True, exist_ok=True)
    require(target.parent.resolve() == target.parent, 'redirected repair output parent')
    stage = target.with_name('.' + target.name)
    if stage.exists():
        require(stage.is_dir() and stage.resolve() == stage, 'redirected repair staging directory')
        shutil.rmtree(stage)
    stage.mkdir()
    try:
        copy_evidence(output, stage, target, receipts, set(ranked['usable_sources']), reserved)
        (stage / 'Plans').mkdir()
        (stage / plan).write_bytes(raw)
        ticket['registry'] = dict(plan_sha256=sha256(raw).hexdigest(),
                                  receipts={p.stem: hash_file(stage / p) for p in receipts})
        ticket['id'] = Identity(ticket)
        ticket_path = stage / 'Repairs' / recipe / 'Ticket.json'
        Publish(ticket_path, ticket)
        Publish(stage / 'Repairs' / 'Classes.json', {'tickets': {recipe: ticket['id']}, 'classes': []})
        Publish(stage / 'RegistryQualification.json', dict(output=str(target), reader=str(reader), reader_revision=revision))
        binding = {'id': ticket['id'], 'recipe': recipe, 'reader_commit': revision, 'owner_commit': owner,
                   'output': str(target), 'registry_config': str(target / 'RegistryQualification.json'),
                   'ticket_sha256': hash_file(ticket_path), 'manifest_sha256': digest(manifest(stage, ticket['id']))}
        require(previous is None or previous == binding, 'gap already exported a different ticket')
        checkpoint(args.checkpoint_dir, 'ticket')
        require(reported(args.config)[3] == pins and current_pin(args, output, item) == (reader, revision),
                'gap snapshot changed before export')
        current_gap(ledger, item, all_items, paths, reserved)
        Publish(binding_path, binding)
        for attempt in range(20):
            try:
                os.replace(stage, target)
                break
            except PermissionError:
                if attempt == 19:
                    raise
                time.sleep(.1)
        return binding
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def bound_ticket(output, binding, item, reader, revision):
    identity, recipe = binding['id'], binding['recipe']
    settings = output / 'RegistryQualification.json'
    require(re.fullmatch(r'[a-f0-9]{24}', identity) and LABEL.fullmatch(recipe)
            and binding['output'] == str(output) and binding['registry_config'] == str(settings), 'invalid repair binding')
    entries = manifest(output, identity)
    path = f'Repairs/{recipe}/Ticket.json'
    require(entries.get(path) == binding['ticket_sha256'], 'exported repair ticket is missing or changed')
    require(digest(entries) == binding['manifest_sha256'], 'isolated repair manifest changed')
    ticket = read(output / path)
    require(ticket['id'] == identity == Identity({k: v for k, v in ticket.items() if k != 'id'})
            and ticket['gap']['job'] == item['id'] and ticket['gap']['id'] == item['gap']
            and ticket['reader_commit'] == binding['reader_commit'] == revision
            and ticket['owner_commit'] == binding['owner_commit'] and pin(settings, output) == (reader, revision),
            'different ticket, base revision or registry settings')
    return ticket, {p: h for p, h in entries.items() if p.startswith('Batches/') and h is not None}


def repair_outcome(repairs, binding, archives, attempts, idle):
    identity, recipe = binding['id'], binding['recipe']
    accepted = Read(repairs / 'Accepted.json', {})
    ready = Read(repairs / 'Ready.json', {}).get('repairs', {})
    require(accepted.keys() <= {identity} and ready.keys() <= {identity}, 'repair index names another ticket')
    rows = [('attempt', Read(repairs / 'Attempts' / identity / 'Verified.json')),
            ('accepted', accepted.get(identity)), ('ready', ready.get(identity))]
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
        attempt = row['attempt']
        require(type(attempt) is int and attempt > 0, 'invalid reader evidence attempt')
        evidence_path = repairs / 'Attempts' / identity / f'{attempt}.ReaderEvidence.json'
        require(row.get('reader_evidence') == str(evidence_path), 'reader evidence belongs to another ticket or attempt')
        evidence = read(registry_file(repairs, evidence_path))
        require(evidence.get('ticket') == identity and evidence.get('base') == binding['reader_commit']
                and evidence.get('owner') == binding['owner_commit'] and evidence.get('candidate') == candidate
                and evidence.get('native_files') == archives, 'reader evidence names a different ticket, base, candidate or archives')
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


def collect(args, output, target, folder, ledger, item, items, paths, pins, reserved):
    binding = Read(folder / 'repair-ticket.json')
    require(binding is not None, 'gap has no exported repair ticket')
    current_gap(ledger, item, items, paths, reserved)
    reader, revision = current_pin(args, output, item)
    require(target.is_dir() and target.resolve() == target and (target / 'Repairs').resolve() == target / 'Repairs',
            'missing or redirected isolated repair output')
    repairs = target / 'Repairs'
    try:
        dispatch = link_lock(repairs / 'Dispatch.lock')
    except Busy:
        dispatch = None
    try:
        ticket, archives = bound_ticket(target, binding, item, reader, revision)
        outcome = repair_outcome(repairs, binding, archives, args.attempts, idle=dispatch is not None)
        result = dict(outcome)
        result.update(job=args.job, gap=ticket['gap']['id'], ticket=binding['id'], ticket_sha256=binding['ticket_sha256'],
                      base=binding['reader_commit'], source_hashes=ticket['gap']['source_hashes'],
                      native_acceptance='not_established')
        if result['status'] != 'repair_pending':
            checkpoint(args.checkpoint_dir, 'result')
            require(reported(args.config)[3] == pins and current_pin(args, output, item) == (reader, revision),
                    'gap snapshot changed during collection')
            current_gap(ledger, item, items, paths, reserved)
            bound_ticket(target, binding, item, reader, revision)
            require(repair_outcome(repairs, binding, archives, args.attempts, idle=dispatch is not None) == outcome,
                    'dispatcher outcome changed during collection')
            Publish(folder / 'repair-result.json', result)
        return result
    finally:
        if dispatch is not None:
            os.close(dispatch)


def link_lock(path):
    require(path.resolve() == path, 'redirected repair lock')
    return lock(path)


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
        output = Path(registry['output']).resolve()
        args.repo = args.repo.resolve(strict=True)
        _, paths, items, pins, _ = reported(args.config)
        item = next((i for i in items if i['id'] == args.job), None)
        require(item is not None, 'gap job is stale or missing from the current ranking')
        require(item['decision'] in ('repair_tool', 'investigate_reader'), 'gap is held or not a reader repair decision')
        store = paths['store'].resolve(strict=True)
        target = store / 'gap-repairs' / args.job[:24]
        require(not target.is_relative_to(output) and not output.is_relative_to(target),
                'isolated repair output overlaps the original registry')
        folder = job_directory(store / 'gap-attempts', args.job, create=args.command == 'export')
        require(folder.is_dir() and folder.resolve() == folder, 'missing or redirected gap attempt directory')
        fd = link_lock(folder / 'repair-link.lock')
        try:
            with Ledger(store) as ledger:
                action = export if args.command == 'export' else collect
                result = action(args, output, target, folder, ledger, item, items, paths, pins, reservations())
        finally:
            os.close(fd)
        print(json.dumps(result, sort_keys=True))
        return 0
    except (Busy, OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error, subprocess.SubprocessError) as error:
        print('gap repair link refused: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
