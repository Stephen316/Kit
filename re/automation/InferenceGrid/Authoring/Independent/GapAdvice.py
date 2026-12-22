# SPDX-License-Identifier: MIT
"""Offline-only, proposal-only adapter for one design-decision gap."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
AUTOMATION = HERE.parents[2]
sys.path[:0] = [str(HERE), str(AUTOMATION)]
from GapExperiments import Recipes
from GapRanking import Splits
from InferenceInputs import parse_metadata, read_file
from Investigator.Actions import array, obj, validate
from Investigator.Privacy import check_public
from Investigator.Storage import digest, read, record, reserve
from Processes import finish_process, group_running, process_start, start_process, stop_orphan
from Supervisor import Busy, lock

FIXTURE = HERE / 'Fixtures' / 'GapAdviceProvider.py'
MISSING = ['separate bounded operator authorization', 'independently pinned executable identity',
           'verified tool-free launch isolation for that exact executable and environment',
           'approved cited-evidence response schema and process-tree-bounded live transport']
STATES = {'executable', 'retained_controls', 'missing_primitive', 'incomplete_controls', 'exhausted'}


def packet_for(selection, ranking, index):
    if (selection.get('schema_version') != 1 or ranking.get('schema_version') != 1
            or selection.get('capture_authorized') is not False or ranking.get('capture_authorized') is not False
            or type(index) is not int or not 0 <= index < len(selection['decisions'])
            or len(selection['decisions']) != len(ranking['ranked'])):
        raise ValueError('invalid selection and ranking')
    decision, gap = selection['decisions'][index], ranking['ranked'][index]
    if (decision.get('decision') != 'design_decision' or decision.get('capture_authorized') is not False
            or any(decision.get(k) != gap.get(k) for k in ('gap', 'stage', 'reason', 'owner', 'files', 'designs', 'blocked'))
            or set(decision['sources']) != set(gap['sources'])
            or set(decision['usable_sources']) != set(gap['usable_sources'])):
        raise ValueError('decision does not match ranked design gap')
    sources = decision['usable_sources']
    splits = Splits()
    if (not isinstance(sources, list) or not 1 <= len(sources) <= 1000000
            or len(set(sources)) != len(sources) or not set(sources) <= set(decision['sources'])
            or any(ranking['parts'].get(s, {}).get('split') not in ('training', 'discovery', 'unregistered')
                   or splits.get(s) in ('holdout', 'quarantine')
                   or any('single turbo dual overhead cam v8' in p.casefold()
                          or 'hidden canaries' in p.casefold() or 'hiddencanaries' in p.casefold()
                          for p in ranking['parts'][s].get('paths', [])) for s in sources)):
        raise ValueError('usable evidence includes missing or reserved sources')
    recipes = decision['recipes']
    states = decision['states']
    if (not isinstance(recipes, list) or not 2 <= len(recipes) <= 16 or len(set(recipes)) != len(recipes)
            or tuple(recipes) != Recipes(decision['owner']) or set(states) != set(recipes)
            or any(r == 'P05' or r.startswith('revolve-') or states[r] not in STATES for r in recipes)):
        raise ValueError('reserved, unsupported or changed candidate recipes')
    if any(selection.get('experiments', {}).get(r, {}).get('status') != states[r] for r in recipes):
        raise ValueError('candidate state does not match selection')
    stage = decision['stage']
    if stage not in ('undecoded_feature', 'unverified_semantics', 'uninterpreted_code'):
        raise ValueError('unsupported design stage')
    evidence = [{'id': 'E0', 'kind': 'usable_source_count', 'value': len(sources)}]
    choices = []
    for i, recipe in enumerate(recipes, 1):
        eid = 'E' + str(i)
        evidence.append({'id': eid, 'kind': 'recipe_state', 'recipe': recipe, 'value': states[recipe]})
        choices.append(recipe)
    packet = {'schema': 1, 'stage': stage, 'evidence': evidence, 'options': choices}
    check_public(packet)
    if len(json.dumps(packet).encode()) > 8192:
        raise ValueError('packet exceeds 8 KiB')
    return packet


def load_inputs(selection_path, ranking_path, index):
    selection_raw = read_file(selection_path, 32 * 1024 * 1024)
    ranking_raw = read_file(ranking_path, 32 * 1024 * 1024)
    selection, ranking = parse_metadata(selection_raw), parse_metadata(ranking_raw)
    if selection.get('ranking_sha256') != sha256(ranking_raw).hexdigest():
        raise ValueError('selection ranking pin differs')
    return packet_for(selection, ranking, index), (sha256(selection_raw).hexdigest(), sha256(ranking_raw).hexdigest())


def validate_response(response, packet):
    schema = obj({'choice': {'type': 'string', 'enum': ['abstain', *packet['options']]},
                  'evidence_ids': array({'type': 'string', 'enum': [e['id'] for e in packet['evidence']]}, 0, 16)})
    validate(response, schema)
    ids = response['evidence_ids']
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate evidence citation')
    if response['choice'] == 'abstain':
        if ids:
            raise ValueError('abstention must not cite a selection')
    else:
        required = next(e['id'] for e in packet['evidence'] if e.get('recipe') == response['choice'])
        if not ids or required not in ids or 'E0' not in ids:
            raise ValueError('choice requires usable evidence and its own recipe state')
    return response


def run_fixture(packet, folder, mode, seconds, marker=None):
    output = folder / 'FixtureOutput.json'
    argv = [sys.executable, '-B', str(FIXTURE), mode]
    if marker is not None:
        argv.append(str(marker))
    env = {key: os.environ[key] for key in ('SYSTEMROOT', 'WINDIR', 'PATH', 'TEMP', 'TMP') if key in os.environ}
    env['GAP_ADVICE_PACKET'] = json.dumps(packet, separators=(',', ':'))
    process = gate = started = None
    try:
        with output.open('xb') as stream:
            process, gate = start_process(argv, str(HERE), env, stream, subprocess.DEVNULL)
            started = process_start(process.pid, live=True)
            if not started:
                raise OSError('fixture process identity unavailable')
            record(folder / 'Session.json', {'pid': process.pid, 'start': started,
                                             'job_name': getattr(process, 'job_name', None)})
            if sys.platform == 'win32':
                process.resume()
            else:
                os.write(gate, b'x')
                os.close(gate)
                gate = None
            deadline = time.monotonic() + seconds
            while True:
                if output.stat().st_size > 8192:
                    raise ValueError('fixture output exceeds 8 KiB')
                result = finish_process(process)
                if result is not None:
                    if result['exit_status'] != 0 or result['signal'] is not None:
                        raise ValueError('fixture unavailable or failed')
                    break
                if time.monotonic() >= deadline:
                    raise TimeoutError('fixture timed out')
                time.sleep(.02)
        raw = output.read_bytes()
        if len(raw) > 8192:
            raise ValueError('fixture output exceeds 8 KiB')
        def unique(pairs):
            value = dict(pairs)
            if len(value) != len(pairs):
                raise ValueError('duplicate response field')
            return value
        return validate_response(json.loads(raw, object_pairs_hook=unique), packet)
    finally:
        try:
            if gate is not None:
                os.close(gate)
            if process is not None and started and process_start(process.pid) == started:
                if not stop_orphan(process.pid, started, 1, getattr(process, 'job_name', None)):
                    raise OSError('fixture process tree could not be stopped')
                finish_process(process)
        finally:
            if process is not None and sys.platform == 'win32':
                process.close()


def advise(selection_path, ranking_path, index, ledger, mode, seconds, limit, marker=None):
    packet, pins = load_inputs(selection_path, ranking_path, index)
    if mode == 'disabled':
        return {'status': 'disabled', 'missing_prerequisites': MISSING, 'proposal': None}
    if mode not in {'valid', 'abstain', 'malformed', 'extra', 'unlisted', 'uncited', 'nonexistent', 'miscited',
                     'contradictory', 'timeout', 'unavailable', 'oversized', 'wait'}:
        raise ValueError('unsupported fixture mode')
    if not 1 <= seconds <= 30 or not 1 <= limit <= 100:
        raise ValueError('invalid offline fixture limits')
    if not ledger.is_absolute() or ledger.is_symlink():
        raise ValueError('fixture ledger must be an absolute, trusted directory')
    ledger.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = ledger.lstat()
    if (not stat.S_ISDIR(info.st_mode) or (os.name == 'posix'
            and (info.st_uid != os.getuid() or info.st_mode & 0o077))):
        raise ValueError('fixture ledger must be owner-private')
    owner = lock(ledger / 'GapAdvice.lock')
    try:
        folder = ledger / 'GapAdvice' / digest(packet)
        authorization = {'mode': 'limited', 'total_calls': limit, 'basis': 'offline-fixture-only',
                         'approved_at': '2026-01-01T00:00:00+00:00'}
        if not (folder / 'Request.json').exists():
            if folder.exists():
                return {'status': 'interrupted', 'proposal': None}
            deadline = time.monotonic() + seconds
            reserve(ledger, folder, authorization, lambda: time.monotonic() >= deadline)
            record(folder / 'Packet.json', packet)
            try:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('fixture reservation deadline expired')
                response = run_fixture(packet, folder, mode, remaining, marker)
                try:
                    current = load_inputs(selection_path, ranking_path, index) == (packet, pins)
                except (OSError, ValueError, TypeError, KeyError):
                    current = False
                if not current:
                    outcome = {'status': 'stale', 'proposal': None}
                else:
                    outcome = {'status': 'abstained' if response['choice'] == 'abstain' else 'proposal',
                               'proposal': response if response['choice'] != 'abstain' else None}
            except (OSError, ValueError, TypeError, TimeoutError, json.JSONDecodeError) as error:
                outcome = {'status': 'unavailable', 'proposal': None, 'reason': str(error)[:200]}
            outcome.update(capture_authorized=False, verified_rule=False, native_acceptance='not_established')
            record(folder / 'Outcome.json', outcome)
        else:
            if not (folder / 'Packet.json').is_file() or read(folder / 'Packet.json') != packet:
                return {'status': 'interrupted', 'proposal': None}
            if not (folder / 'Outcome.json').is_file():
                session_path = folder / 'Session.json'
                if session_path.is_file():
                    session = read(session_path)
                    pid, started = session['pid'], session['start']
                    observed = process_start(pid)
                    if observed == started:
                        if not stop_orphan(pid, started, 1, session['job_name']):
                            raise OSError('interrupted fixture tree could not be stopped')
                    elif sys.platform != 'win32' and group_running(pid):
                        raise OSError('interrupted fixture group has no verified leader')
                return {'status': 'interrupted', 'proposal': None}
            outcome = read(folder / 'Outcome.json')
        if (not isinstance(outcome, dict) or set(outcome) - {'status', 'proposal', 'reason', 'capture_authorized',
                                                           'verified_rule', 'native_acceptance'}
                or outcome.get('status') not in ('proposal', 'abstained', 'stale', 'unavailable')
                or outcome.get('capture_authorized') is not False or outcome.get('verified_rule') is not False
                or outcome.get('native_acceptance') != 'not_established'
                or (outcome.get('status') == 'proposal') != (outcome.get('proposal') is not None)):
            raise ValueError('invalid saved advice outcome')
        try:
            current = load_inputs(selection_path, ranking_path, index) == (packet, pins)
        except (OSError, ValueError, TypeError, KeyError):
            current = False
        if not current:
            return {'status': 'stale', 'proposal': None}
        if outcome.get('proposal') is not None:
            validate_response(outcome['proposal'], packet)
        return dict(outcome, packet_sha256=digest(packet), capture_authorized=False,
                    verified_rule=False, native_acceptance='not_established')
    finally:
        os.close(owner)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--ledger', type=Path, required=True)
    parser.add_argument('--fixture-mode', default='disabled')
    parser.add_argument('--seconds', type=int, default=5)
    parser.add_argument('--limit', type=int, default=4)
    parser.add_argument('--marker', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    job = os.environ.get('GAP_JOB')
    try:
        selection = Path(os.environ['GAP_SELECTION'])
        ranking = Path(os.environ['GAP_RANKING'])
        result = advise(selection, ranking, int(os.environ['GAP_INDEX']), args.ledger,
                        args.fixture_mode, args.seconds, args.limit, args.marker)
        if job:
            # Advice is not evidence and never marks the gap completed.
            detail = '; missing: ' + '; '.join(MISSING) if result['status'] == 'disabled' else ''
            record(Path(os.environ['GAP_RESULT']), {'job': job, 'outcome': 'waiting_evidence',
                   'reason': 'advice ' + result['status'] + detail + '; proposal does not establish a rule or authorize capture',
                   'evidence': []})
        print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, Busy) as error:
        if job and 'GAP_RESULT' in os.environ:
            record(Path(os.environ['GAP_RESULT']), {'job': job, 'outcome': 'waiting_evidence',
                   'reason': 'advice unavailable: ' + str(error)[:1800], 'evidence': []})
            return 0
        print('gap advice refused: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
