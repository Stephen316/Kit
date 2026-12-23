# SPDX-License-Identifier: MIT
"""Inspect the gap pipeline register and a retained controller without launching work or changing any of its files."""
import argparse
import ast
from collections import Counter
from contextlib import closing, contextmanager, nullcontext
from functools import partial
import json
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
AUTOMATION = HERE.parents[2]
sys.path.insert(0, str(AUTOMATION))
from Processes import process_start
from Artifacts import Artifacts
from Ledger import Ledger
from Records import digest
import GapProgress
from GapProgress import CAPTURE, OFFLINE, RULE
GapIntake = GapProgress.GapIntake

REGISTER = ROOT / 're/automation/Planning/GapPipeline.json'
STATES = {'live_in_tree', 'implemented_disconnected', 'draft', 'missing',
          'blocked_on_windows', 'blocked_on_solidworks', 'blocked_on_evidence'}
DATABASE = 'ledger.sqlite3'
# Copied together: a journal left by a killed writer is then rolled back in the copy, never in the store.
COPIED = (DATABASE, DATABASE + '-journal', DATABASE + '-wal')
HEARTBEAT_SECONDS = 300
EXAMPLES = 3
NAMES_SHOWN = 12
MEANING = {
    'completed': 'finished, and the evidence behind its result still checks out',
    'queued': 'ready to run at the next wake',
    'running': 'running now',
    'waiting_owner': 'cannot be done offline; waits for a person, a new part or the capture owner',
    'waiting_configuration': 'offline work, but no worker is configured for it',
    'waiting_evidence': 'tried once and held; needs a person or new evidence',
    'rejected': 'tried once; the worker rejected it',
    'failed': 'failed and is not retried by itself',
    'evidence_changed': 'had a result, withdrawn because the evidence behind it changed',
    'waiting_application': 'waits for an application to become available',
}
KINDS = {
    'retained_controls': 'compare retained control parts', 'investigate_reader': 'trace where the reader stops',
    'repair_tool': 'repair a research tool', 'identify_class': 'identify a record class',
    'design_decision': 'settle a design question', 'missing_primitive': 'build a missing building block',
    'incomplete_controls': 'complete a set of control parts', 'irrelevant_contrast': 'confirm that a difference does not matter',
    'retry_infrastructure': 'retry after an infrastructure failure', RULE: 'check a frozen rule on retained evidence',
}
DECISIONS = {
    'reserved_evidence': 'an independent part, because only reserved parts show this gap',
    'reserved_holdout': 'nothing usable: the gap belongs to a reserved family that may not train a rule',
    'deferred': 'nothing: it was set aside as carrying no design intent',
}
HELD = ('read worker.log and result.json in its attempt folder (listed with --json); the queue does not repeat it by itself, '
        'but a changed worker, rule file or evidence makes it new work')


def source_path(value):
    path = (ROOT / value).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError('missing or unsafe repository file: ' + str(value))
    return path


def validate(path):
    register = json.loads(path.read_bytes())
    if register.get('schema_version') != 1 or not isinstance(register.get('items'), list):
        raise ValueError('invalid register schema')
    problems, trees, ids = [], {}, set()
    def tree(name):
        if name not in trees:
            trees[name] = ast.parse(source_path(name).read_text(encoding='utf-8-sig'), filename=name)
        return trees[name]
    for item in register['items']:
        ident = item.get('id')
        if not isinstance(ident, str) or not ident or ident in ids:
            problems.append('missing or duplicate item id: ' + str(ident))
        ids.add(ident)
        for key in ('owner', 'scope', 'delivery', 'acceptance_check', 'evidence', 'next_action',
                    'inputs', 'outputs', 'exit_codes', 'revision_checks', 'resume'):
            if not item.get(key):
                problems.append(f'{ident}: missing {key}')
        if item.get('state') not in STATES:
            problems.append(f'{ident}: invalid state')
        try:
            for name in item['files']:
                source_path(name)
            for spec in item['functions']:
                nodes = ast.walk(tree(spec['path']))
                if not any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == spec['name'] for n in nodes):
                    problems.append(f"{ident}: missing function {spec['path']}:{spec['name']}")
            for edge in item['callers']:
                nodes = list(ast.walk(tree(edge['path'])))
                if edge.get('scope'):
                    scopes = [node for node in nodes if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                              and node.name == edge['scope']]
                    if len(scopes) != 1:
                        problems.append(f"{ident}: caller scope missing or ambiguous {edge['path']}:{edge['scope']}")
                        continue
                    nodes = list(ast.walk(scopes[0]))
                if 'call' in edge:
                    name = edge['call']
                    found = any(isinstance(n, ast.Call) and
                                ((isinstance(n.func, ast.Name) and n.func.id == name) or
                                 (isinstance(n.func, ast.Attribute) and n.func.attr == name)) for n in nodes)
                    modules = {Path(f['path']).stem for f in item['functions'] if f['name'] == name}
                    if modules:
                        found = found and any(isinstance(n, ast.ImportFrom) and n.module and
                                              n.module.split('.')[-1] in modules and
                                              any(alias.name == name for alias in n.names) for n in nodes)
                else:
                    name = edge['literal']
                    found = any(isinstance(n, ast.Constant) and isinstance(n.value, str) and name in n.value for n in nodes)
                    if edge.get('launch'):
                        found = found and any(isinstance(n, ast.Call) and
                                              ((isinstance(n.func, ast.Name) and n.func.id == edge['launch']) or
                                               (isinstance(n.func, ast.Attribute) and n.func.attr == edge['launch']))
                                              for n in nodes)
                if not found:
                    problems.append(f"{ident}: caller reference missing {edge['path']}:{name}")
        except (OSError, ValueError, SyntaxError, KeyError, TypeError) as exc:
            problems.append(f'{ident}: {exc}')
    for item in register['items']:
        for dep in item.get('dependencies', []):
            if dep not in ids:
                problems.append(f"{item.get('id')}: missing dependency {dep}")
    return register, problems


def load_json(path):
    value = json.loads(Path(path).read_bytes())
    if not isinstance(value, dict):
        raise ValueError(f'{path}: expected JSON object')
    return value


def settled_bytes(store, tries=50):
    """The database files, read until two reads in a row agree, so a commit during the copy is not half copied."""
    def once():
        found = {}
        for name in COPIED:
            try:
                found[name] = (store / name).read_bytes()
            except FileNotFoundError:
                found[name] = None
            except PermissionError:
                # Windows refuses a file that a writer is deleting.
                return None
        return found
    for _ in range(tries):
        first = once()
        if first is not None and first == once():
            if first[DATABASE] is None:
                raise ValueError('controller ledger disappeared while it was read')
            return first
        time.sleep(.02)
    raise ValueError('the controller database kept changing while it was copied; report again')


@contextmanager
def private_copy(store):
    """A private folder holding a recovered copy of the controller database, if the store has one, deleted afterwards.

    A read-only connection cannot read a store with a killed writer's journal, and a writable one would roll it back in the store.
    """
    database = Path(store) / DATABASE
    if database.is_symlink():
        raise ValueError('controller ledger is a symbolic link')
    present = database.is_file()
    folder = Path(tempfile.mkdtemp(prefix='gap-report-'))
    try:
        copy = folder / 'store'
        copy.mkdir()
        for _ in range(5 if present else 0):
            shutil.rmtree(copy, ignore_errors=True)
            copy.mkdir()
            for name, raw in settled_bytes(Path(store)).items():
                if raw is not None:
                    (copy / name).write_bytes(raw)
            with closing(sqlite3.connect(copy / DATABASE, timeout=0)) as db:
                if db.execute('PRAGMA quick_check').fetchone()[0] == 'ok':
                    break
        else:
            if present:
                raise ValueError('every copy of the controller database was damaged')
        yield copy
    finally:
        shutil.rmtree(folder, ignore_errors=True)


class CopiedObjects(Artifacts):
    """Stored objects are read from the store; anything a reconciliation writes stays in the copy."""

    def __init__(self, root, original):
        super().__init__(root)
        self.original = Artifacts(original, create=False)

    def path(self, sha256):
        own, theirs = super().path(sha256), self.original.path(sha256)
        return theirs if theirs.is_file() and not own.exists() else own

    def publish(self, staged, sha256):
        if self.original.path(sha256).is_file():
            self.verify(sha256)
            return sha256
        return super().publish(staged, sha256)


class CopiedLedger(Ledger):
    def __init__(self, root, original):
        super().__init__(root)
        self.objects = CopiedObjects(root, original)


def copied_config(config, copy):
    """The same settings pointing at the copy, so GapProgress takes reruns and jobs from it."""
    path = copy.parent / 'Gap.json'
    path.write_text(json.dumps(dict(load_json(config), store=str(copy))), encoding='utf-8')
    return path


def attempt_folder(store, job):
    """GapProgress.job_directory without its tidying: a reader must not remove an empty folder."""
    parent = Path(store) / 'gap-attempts'
    if (parent / job).is_dir():
        return parent / job
    try:
        return parent / job[:24] if GapProgress.read(parent / job[:24] / 'identity.json') == {'job': job} else None
    except (OSError, ValueError):
        return None


def add_evidence_paths(store, entry):
    folder = attempt_folder(store, entry['id'])
    found = [str(folder / name) for name in ('worker.log', 'result.json') if folder and (folder / name).is_file()]
    entry['evidence_paths'] = found + entry.get('evidence_paths', [])


def sessions(copy):
    if not (copy / DATABASE).is_file():
        raise ValueError('controller ledger missing or unsafe')
    with closing(sqlite3.connect(copy / DATABASE)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute('SELECT * FROM gap_sessions').fetchall()
        return {row['job']: dict(row) for row in rows}


def repeated(copy):
    """Repeats of finished attempts whose evidence changed, by attempt base."""
    with closing(sqlite3.connect(copy / DATABASE)) as db:
        columns = {row[1] for row in db.execute('PRAGMA table_info(gap_reruns)')}
        return dict(db.execute('SELECT base,repeats FROM gap_reruns WHERE repeats>0')) if 'repeats' in columns else {}


def alive(pid, started):
    return bool(type(pid) is int and isinstance(started, str) and started and
                process_start(pid, live=True) == started)


def current_running(report, session_rows):
    live, uncertain = [], []
    for item in report.get('running', []):
        row = session_rows.get(item.get('id'), {})
        if row.get('phase') not in (None, 'settled', 'published') and alive(row.get('pid'), row.get('process_start')):
            live.append(dict(item, pid=row['pid']))
        else:
            uncertain.append(dict(item, reason='recorded worker is dead or identity cannot be verified; reconcile before retry'))
    return live, uncertain


def queue_depth(copy, selection, snapshot, blocked, uncertain):
    stages = {decision['gap']: decision.get('stage') or 'unknown' for decision in selection['decisions']}
    pin = digest({'ranking': snapshot['ranking_sha256'], 'selection': snapshot['selection_sha256']})
    with closing(sqlite3.connect(copy / DATABASE)) as db:
        jobs = dict(db.execute("SELECT id, state FROM jobs WHERE kind LIKE 'gap.%'"))
        by_id = {job: GapProgress.RULE if decision == GapProgress.RULE else stages.get(json.loads(identity)['gap'], 'unknown')
                 for job, decision, identity in db.execute('SELECT id, decision, identity FROM gap_items WHERE snapshot=?', (pin,))}
    stale = {row['id'] for row in uncertain}
    blocked_states = {row['id']: row.get('state') for row in blocked}
    counts = {}
    for job, stage in by_id.items():
        state = ('unknown_stale_running' if job in stale else
                 blocked_states.get(job) or jobs.get(job, 'waiting_owner'))
        stage_counts = counts.setdefault(stage, Counter())
        stage_counts[state] += 1
    return {stage: dict(states) for stage, states in counts.items()}


def supervisor_running(output, record):
    """True when the recorded process lives and holds the lock a supervisor keeps for its whole life.

    The lock file is never written, so a read-only look cannot meet a half-written database there.
    """
    if record.get('status') == 'stopped' or not process_start(record.get('pid'), live=True):
        return False
    path = output / 'Supervisor.sqlite3'
    if not path.is_file():
        return False
    try:
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=0)) as db:
            db.execute('SELECT count(*) FROM sqlite_master').fetchone()
    except sqlite3.OperationalError as error:
        if error.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            return True
        raise
    return False


def supervisor_status(path, heartbeat=HEARTBEAT_SECONDS):
    if not path:
        return {'state': 'unknown', 'reason': 'supervisor status not supplied'}
    status = load_json(path)
    running = supervisor_running(Path(path).resolve().parent, status)
    updated = status.get('updated')
    age = time.time() - updated if isinstance(updated, (int, float)) and not isinstance(updated, bool) else None
    beat = 'missing' if age is None else 'fresh' if age <= heartbeat else 'old'
    attempts_path = Path(path).parent / 'Attempts.json'
    attempts = load_json(attempts_path) if attempts_path.is_file() else {}
    workers = {}
    for name, item in status.get('workers', {}).items():
        state = item.get('state', 'unknown')
        if state in ('running', 'starting', 'active'):
            record = attempts.get(name, {})
            state = ('running' if item.get('pid') == record.get('pid') and
                     alive(record.get('pid'), record.get('start')) else 'unknown (identity not verified)')
        workers[name] = {'state': state, 'summary': item.get('summary'), 'detail': item.get('detail')}
    state = ('not running' if not running else 'running' if beat == 'fresh'
             else f'running, but its last heartbeat is older than {heartbeat} seconds' if beat == 'old' else 'running, without a heartbeat')
    return {'state': state, 'running': running, 'heartbeat': beat, 'heartbeat_limit_seconds': heartbeat,
            'recorded_status': status.get('status', 'unknown'),
            'workers': workers, 'evidence': str(path), 'attempts_evidence': str(attempts_path) if attempts_path.is_file() else None}


def collect(config, store, supervisor, exposure, copy=None, seen=None, heartbeat=HEARTBEAT_SECONDS):
    """The technical status. Every database read uses the private copy; seen receives what the plain report needs."""
    seen = {} if seen is None else seen
    info = {'status': 'unknown', 'running': [], 'last_verified_progress': None,
            'queue_by_stage': 'unknown', 'blocked': [], 'next_action': 'unknown',
            'discovery': 'unknown', 'accepted_capabilities': 0,
            'accepted_note': 'no capability acceptance gate verified; independent rule qualification is not native acceptance',
            'exposure': 'unknown (no exposure report supplied)', 'native_acceptance': 'not_established'}
    try:
        watcher = supervisor_status(supervisor, heartbeat)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error) as exc:
        watcher = {'state': 'unknown', 'reason': str(exc)}
    selection = report = None
    session_rows = {}
    if config:
        raw = seen['raw'] = load_json(config)
        try:
            cfg, paths, items, _, _ = GapProgress.reported(copied_config(config, copy))
        except GapProgress.EmptyIntake as exc:
            seen['empty'] = str(exc)
            return dict(info, reason=str(exc), work_state='waiting', complete=False, supervisor=watcher, store=str(store))
        selection = load_json(paths['selection'])
        seen.update(cfg=cfg, paths=paths, items=items)
        if not (copy / DATABASE).is_file():
            info['reason'] = 'controller store not initialized; wake is required before current status'
        else:
            session_rows = sessions(copy)
            by_item = {}
            report = GapProgress.status(copy, items, cfg['workers'], paths['stop_marker'],
                                        open_ledger=partial(CopiedLedger, original=store), by_item=by_item)
            for entry in report['blocked'] + report['running'] + [e for e in [report['last_verified_progress']] if e]:
                add_evidence_paths(store, entry)
            info.update(report)
            info['source'] = 'current controller verification'
            seen.update(report=report, states=by_item, repeats=repeated(copy))
        if 'intake' in raw:
            state = Path(raw['intake']['state'])
            info['intake'] = {'held': GapIntake.load(state / 'Current.json').get('held', {}),
                              'failure': GapIntake.load(state / 'Failure.json') or None}
    elif store:
        session_rows = sessions(copy)
        report_path = store / 'GapProgress.json'
        report = load_json(report_path)
        info.update(report)
        info['source'] = 'cached report; progress and queue freshness unknown'
        info['status'] = 'unknown (cached report; current status not verified)'
        info['last_verified_progress'] = None
        info['discovery'] = 'unknown (cached results not reverified)'
        snapshot = report.get('snapshot') or {}
        try:
            artifacts = Artifacts(store, create=False)
            pin = snapshot['selection_sha256']
            artifacts.verify(pin)
            selection = load_json(artifacts.path(pin))
        except (KeyError, OSError, ValueError, TypeError):
            selection = None
    else:
        report, session_rows = {}, {}
        info['reason'] = 'no config or store supplied'
    if report is not None:
        live, uncertain = current_running(report, session_rows)
        seen['uncertain'] = len(uncertain)
        info['running'] = live
        info['blocked'] = list(report.get('blocked', [])) + uncertain
        if uncertain:
            info['status'] = 'unknown (stale running record; recovery needed)'
        if selection:
            by_gap = {row['gap']: row for row in selection.get('decisions', [])}
            for row in info['blocked'] + live + ([info['last_verified_progress']] if info.get('last_verified_progress') else []):
                detail = by_gap.get(row.get('gap'), {})
                row['stage'] = detail.get('stage', 'unknown')
                row['typed_owner'] = detail.get('owner') or 'unknown'
                row['owner'] = 'unknown (no accountable owner recorded)'
                row['next'] = row.get('next') or detail.get('next') or 'unknown'
            info['queue_by_stage'] = {'states': queue_depth(copy, selection, report['snapshot'], info['blocked'], uncertain),
                                      'note': 'ledger states, including held and completed; not all queued items are eligible'}
    info['accepted_capabilities'] = 0
    info['accepted_note'] = 'no capability acceptance gate verified; independent rule qualification is not native acceptance'
    if info.get('source') == 'current controller verification':
        if info.get('status') == 'stopped':
            info['work_state'] = 'stopped'
        elif info.get('running') or info.get('status') == 'ready':
            info['work_state'] = 'eligible_or_running'
        elif info.get('status') == 'waiting':
            condition = (info.get('wait') or {}).get('condition', '')
            info['work_state'] = ('no_eligible_work' if condition.startswith(('no eligible offline action',
                                      'offline work is finished')) else 'waiting')
        else:
            info['work_state'] = 'unknown'
    else:
        info['work_state'] = 'unknown'
    info['complete'] = False
    info['completion_reason'] = 'no pipeline completion or native acceptance gate has been established'
    info['supervisor'] = watcher
    if exposure:
        try:
            frozen = load_json(exposure)
            info['exposure'] = {'recorded_status': frozen.get('status', 'unknown'),
                                'held': frozen.get('held', 'unknown'),
                                'evidence': str(exposure), 'freshness': 'not reverified'}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            info['exposure'] = {'state': 'unknown', 'reason': str(exc)}
    if store:
        info['store'] = str(store)
    return info


def plain(text):
    """Recorded reasons without long hexadecimal identities, which mean nothing to a reader."""
    return re.sub(r'[0-9a-f]{17,}', '…', str(text))[:240]


def counted(number, word):
    return f'{number} {word}' + ('' if number == 1 else 's')


def task_key(item):
    return item['gap'] + ('/rule' if item['decision'] == RULE else '')


def need(item, state, reason, workers, supervised):
    """What one open task waits for and how it resumes, in words that group equal cases."""
    decision = item['decision']
    if state == 'evidence_changed':
        if 'next wake repeats' in reason:
            return ('a repeat: the evidence behind its result changed, so the result was withdrawn', 'nothing; the next wake repeats it')
        return ('a person: its evidence changed again after three repeats',
                'find what keeps changing the evidence; a changed worker or evidence makes it new work')
    if state == 'running':
        return ('the attempt that is running now', 'nothing; wait for it to finish')
    if state == 'queued':
        return ('its turn to run', 'nothing; the supervisor runs it at its next wake' if supervised
                else 'start the supervisor, or run one wake by hand')
    if decision in CAPTURE:
        return ('a SOLIDWORKS capture, which only its owner may admit and run',
                'the capture owner admits and runs it; this pipeline never starts a capture')
    if decision not in OFFLINE and decision != RULE:
        return (DECISIONS.get(decision, f'a decision by its owner ({decision})'), item['next'])
    if state in ('waiting_evidence', 'rejected', 'failed'):
        return (f'a person: an attempt to {KINDS[decision]} ended without a usable result ({plain(reason)})', HELD)
    if state == 'waiting_owner':
        return ('a wake to take it into the queue', 'nothing if the supervisor runs; otherwise run one wake')
    if state == 'waiting_configuration' or decision not in workers:
        return (f'a worker to {KINDS[decision]}; none is configured',
                f'configure an offline worker for "{decision}" in the gap settings, or do each step by hand (listed with --json)')
    return (f'the controller ({MEANING.get(state, state)})', plain(reason) or 'inspect the store')


def currency(raw, seen, info):
    """Whether the figures may be read as current, and every reason they may not."""
    intake, notes = raw.get('intake'), []
    failure = changed = None
    if intake:
        state = GapIntake.settings(intake)[1]
        failure = GapIntake.load(state / 'Failure.json') or None
        try:
            changed = GapIntake.pending(intake)
        except (OSError, ValueError) as exc:
            notes.append(f'Whether the parts folder changed could not be checked: {plain(exc)}.')
    if failure:
        notes.append(f"The last intake step failed ({plain(failure.get('reason', 'no reason recorded'))}); "
                     'no gap figure from the ranking before it is shown as current.')
    elif seen.get('empty'):
        notes.append(f"There is no current ranking ({plain(seen['empty'])}), so no gap figures are shown.")
    elif changed:
        notes.append('The parts folder has changed since this ranking was made; the gap figures below describe the ranking from before the change.')
    if 'report' not in seen and 'empty' not in seen:
        notes.append('The queue has not started on this store yet: no wake has run.')
    watcher = info.get('supervisor') or {}
    if watcher.get('reason') == 'supervisor status not supplied':
        notes.append('No supervisor status file was named (--supervisor), so this report cannot say whether anything is working on the queue.')
    elif 'running' not in watcher:
        notes.append(f"The supervisor's state is unknown: {plain(watcher.get('reason', 'its status could not be read'))}.")
    elif not watcher['running']:
        notes.append('The supervisor is not running: nothing works on the queue and nothing watches the parts folder.')
    elif watcher['heartbeat'] != 'fresh':
        notes.append(f"The supervisor still holds its lock, but its last heartbeat is missing or older than {watcher['heartbeat_limit_seconds']} seconds; it may be stuck.")
    stopped = bool(raw.get('stop_marker')) and Path(raw['stop_marker']).exists()
    if stopped:
        notes.append('The stop marker exists, so no new work is admitted until an owner removes it.')
    if seen.get('uncertain'):
        notes.append(f"{counted(seen['uncertain'], 'task')} recorded as running, but the process is gone or cannot be identified; the next wake settles it.")
    states = seen.get('states', {})
    outside = sum(1 for i in seen.get('items', []) if (i['decision'] in OFFLINE or i['decision'] == RULE) and states.get(i['id']) == 'waiting_owner')
    if outside:
        notes.append(f'{counted(outside, "task")} of this ranking not in the queue yet; the next wake adds them.')
    up_to_date = not notes and watcher.get('running') is True
    return {'up_to_date': up_to_date, 'intake_failed': plain(failure.get('reason', '')) if failure else None,
            'no_current_ranking': None if failure else seen.get('empty'), 'folder_changed_since_ranking': changed,
            'watched_folder': bool(intake), 'supervisor': watcher.get('state', 'unknown'),
            'supervisor_running': watcher.get('running'), 'heartbeat': watcher.get('heartbeat'), 'stopped': stopped, 'notes': notes}


def parts_seen(raw, seen, failed):
    """Parts read, held and unusable, by name; the second value maps each name to its content for the remembered report."""
    held = {}
    if raw.get('intake'):
        state = GapIntake.settings(raw['intake'])[1]
        pointer = GapIntake.load(state / 'Current.json')
        names, held = dict(pointer.get('files', {})), pointer.get('held', {})
        batch = GapIntake.current(state) if pointer else None
        ranking = GapProgress.read(batch / 'Ranking.json') if batch and (batch / 'Ranking.json').is_file() else {}
    else:
        ranking = GapProgress.read(seen['paths']['ranking']) if 'paths' in seen else {}
        names = {}
        rows = [((row.get('paths') or [''])[0], pin) for pin, row in ranking.get('parts', {}).items()]
        for path, pin in sorted(rows + [('', pin) for pin in ranking.get('unavailable', {})]):
            name = Path(path).name or 'content ' + pin[:12]
            names[name if name not in names else f'{name} (content {pin[:12]})'] = pin
    unusable = ranking.get('unavailable', {})
    read = sorted(name for name, pin in names.items() if pin not in unusable)
    return {'watched_folder': bool(raw.get('intake')), 'from_last_ranking': bool(failed), 'read': read, 'read_count': len(read),
            'different_contents': len({names[name] for name in read}),
            'held': [{'part': name, 'why': plain(held[name])} for name in sorted(held)],
            'unusable': [{'part': name, 'why': plain(unusable[pin])} for name, pin in sorted(names.items()) if pin in unusable]}, names


def gap_states(items, states):
    counts = Counter(states[item['id']] for item in items)
    return {'gaps': len({item['gap'] for item in items}), 'tasks': len(items), 'rule_checks': sum(item['decision'] == RULE for item in items),
            'by_state': [{'state': state, 'meaning': MEANING.get(state, 'a controller state this report does not describe'), 'count': number}
                         for state, number in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))]}


def waiting(items, states, report, workers, supervised):
    reasons = {row['id']: row.get('reason', '') for row in report['blocked']}
    groups = {}
    for item in items:
        state = states[item['id']]
        if state != 'completed':
            groups.setdefault(need(item, state, reasons.get(item['id'], ''), workers, supervised), []).append(item['gap'])
    rows = [{'count': len(gaps), 'waiting_for': key[0], 'resume': key[1], 'examples': gaps[:EXAMPLES]} for key, gaps in groups.items()]
    return sorted(rows, key=lambda row: (-row['count'], row['waiting_for'], row['resume']))


def results(items, states, report, repeats):
    reasons = {row['id']: row.get('reason', '') for row in report['blocked']}
    withdrawn = [item for item in items if states[item['id']] == 'evidence_changed']
    again = [item for item in items if repeats.get(item['base'])]
    latest = report.get('last_verified_progress')
    return {'standing': sum(states[item['id']] == 'completed' for item in items),
            'standing_gaps': [item['gap'] for item in items if states[item['id']] == 'completed'],
            'latest': latest['gap'] if latest else None,
            'withdrawn_now': len(withdrawn), 'withdrawn_gaps': [item['gap'] for item in withdrawn],
            'withdrawn_repeated_next_wake': sum('next wake repeats' in reasons.get(item['id'], '') for item in withdrawn),
            'withdrawn_before_and_repeated': len(again), 'repeats': sum(repeats[item['base']] for item in again)}


def progress(store, seen, info):
    """The plain report's facts, and what the next report compares with (None when there are no current figures)."""
    facts = {'schema_version': 1, 'store': str(store), 'native_acceptance': 'not_established', 'accepted_capabilities': 0}
    if 'error' in seen or 'raw' not in seen:
        return dict(facts, available=False, reason=plain(seen.get('error', 'no configuration was read'))), None
    raw = seen['raw']
    facts['current'] = currency(raw, seen, info)
    failed = facts['current']['intake_failed']
    facts['parts'], names = parts_seen(raw, seen, failed)
    if 'report' not in seen:
        facts['gaps_shown'] = False
        facts['gaps_why'] = facts['current']['notes'][0] if facts['current']['notes'] else 'no current figures'
        return facts, None
    items, states, report = seen['items'], seen['states'], seen['report']
    facts['gaps_shown'] = True
    facts['gaps'] = gap_states(items, states)
    facts['waiting'] = waiting(items, states, report, seen['cfg']['workers'], facts['current']['supervisor_running'] is True)
    facts['results'] = results(items, states, report, seen.get('repeats', {}))
    memo = {'schema_version': 1, 'store': str(store),
            'tasks': {task_key(item): states[item['id']] for item in items},
            'parts': dict(sorted(names.items())),
            'results': {item['id']: task_key(item) for item in items if states[item['id']] == 'completed'},
            'withdrawn': {item['id']: task_key(item) for item in items if states[item['id']] == 'evidence_changed'}}
    return facts, memo


def compare(old, new):
    gap = lambda key: key.split('/')[0]
    moved = {}
    for key, state in new['tasks'].items():
        before = old['tasks'].get(key)
        if before is not None and before != state:
            moved.setdefault((before, state), []).append(gap(key))
    gaps = lambda memo: {gap(key) for key in memo['tasks']}
    lost = set(old['results']) - set(new['results'])
    return {'compared': True,
            'moved': [{'from': a, 'to': b, 'from_meaning': MEANING.get(a, a), 'to_meaning': MEANING.get(b, b), 'count': len(v), 'examples': sorted(v)[:EXAMPLES]}
                      for (a, b), v in sorted(moved.items(), key=lambda pair: (-len(pair[1]), pair[0]))],
            'new_gaps': sorted(gaps(new) - gaps(old)), 'removed_gaps': sorted(gaps(old) - gaps(new)),
            'new_parts': sorted(set(new['parts']) - set(old['parts'])), 'removed_parts': sorted(set(old['parts']) - set(new['parts'])),
            'changed_parts': sorted(name for name in set(new['parts']) & set(old['parts']) if new['parts'][name] != old['parts'][name]),
            'new_results': sorted(gap(new['results'][job]) for job in set(new['results']) - set(old['results'])),
            'withdrawn_results': sorted(({'gap': gap(old['results'][job]),
                                          'why': 'its evidence changed' if job in new['withdrawn'] else 'the ranking, reader or worker changed, so it no longer counts'}
                                         for job in lost), key=lambda row: (row['gap'], row['why']))}


def remembered(path, memo):
    """Compare with the remembered report and keep this one in its place. Without current figures the old one stays."""
    if path is None:
        return {'compared': False, 'why': 'no file was named to remember reports in (--remember)'}
    if memo is None:
        return {'compared': False, 'remembered': str(path), 'why': 'there are no current figures, so ' +
                ('the remembered report was kept as it was' if path.is_file() else 'nothing was remembered yet')}
    try:
        old = GapProgress.read(path) if path.is_file() else None
        valid = (old is None or isinstance(old, dict) and old.get('schema_version') == 1
                 and all(isinstance(old.get(key), dict) for key in ('tasks', 'parts', 'results', 'withdrawn')))
    except (OSError, ValueError):
        valid = False
    if not valid:
        result = {'compared': False, 'why': 'the remembered report could not be read; it was replaced by this one'}
    elif old is None:
        result = {'compared': False, 'first': True, 'why': 'this is the first report remembered there, so there is nothing to compare with'}
    elif old['store'] != memo['store']:
        result = {'compared': False, 'why': f"the remembered report described another store ({old['store']}); it now remembers this one"}
    else:
        result = compare(old, memo)
    GapProgress.atomic(path, memo)
    return dict(result, remembered=str(path))


def shown(names):
    extra = len(names) - NAMES_SHOWN
    return ', '.join(names[:NAMES_SHOWN]) + (f' and {extra} more (all listed with --json)' if extra > 0 else '')


def gap_list(gaps, total=None):
    total = len(gaps) if total is None else total
    words = ', '.join('gap ' + g for g in gaps[:EXAMPLES])
    return words + (f' and {total - EXAMPLES} more' if total > EXAMPLES else '')


def render(facts):
    lines = [f"Gap research progress for {facts['store']}",
             'Nothing here has been accepted by SOLIDWORKS: native acceptance has not been established, '
             'and every result below is an offline research result only.', '']
    if facts.get('available') is False:
        return lines + [f"No report could be made: {facts['reason']}"]
    current, parts = facts['current'], facts['parts']
    lines.append('Is this current?')
    if current['up_to_date']:
        lines.append('  Yes: the supervisor is running with a recent heartbeat, and ' +
                     ('the parts folder still matches the ranking.' if current['watched_folder'] else 'the ranking is a fixed file, not a watched folder.'))
    else:
        lines += ['  Not necessarily:'] + ['  - ' + note for note in current['notes']]
    lines += ['', 'Parts']
    lines.append(f"  {counted(parts['read_count'], 'part')} read" + (f": {shown(parts['read'])}" if parts['read'] else '') +
                 (f" ({parts['different_contents']} different contents)" if parts['different_contents'] != parts['read_count'] else '') + '.')
    if parts['from_last_ranking']:
        lines.append('  This list comes from the last ranking that succeeded, not from the folder as it is now.')
    if parts['held']:
        lines.append(f"  {counted(len(parts['held']), 'part')} held and not read:")
        lines += [f"    {row['part']}: {row['why']}" for row in parts['held'][:NAMES_SHOWN]]
    if parts['unusable']:
        lines.append(f"  {counted(len(parts['unusable']), 'part')} the reader could not use:")
        lines += [f"    {row['part']}: {row['why']}" for row in parts['unusable'][:NAMES_SHOWN]]
    if not facts['gaps_shown']:
        lines += ['', 'Gaps', f"  No gap figures are shown. {facts['gaps_why']}"]
    else:
        gaps, outcome = facts['gaps'], facts['results']
        lines += ['', 'Gaps', f"  {counted(gaps['gaps'], 'gap')} in the current ranking, worked on as {counted(gaps['tasks'], 'task')}" +
                  (f" ({gaps['rule_checks']} of them check{'s' if gaps['rule_checks'] == 1 else ''} a frozen rule)" if gaps['rule_checks'] else '') + '.',
                  '  A gap id such as the ones below can be looked up in Ranking.json and Selection.json of the ranking.',
                  '  Tasks by state (the controller\'s own name in brackets):']
        lines += [f"  {row['count']:>6}  {row['meaning']} [{row['state']}]" for row in gaps['by_state']]
        lines += ['', 'What the open tasks are waiting for']
        if not facts['waiting']:
            lines.append('  Nothing: every task has a standing result.')
        for row in facts['waiting']:
            lines += [f"  {row['count']:>6}  waiting for {row['waiting_for']}",
                      f"          To resume: {row['resume']}",
                      f"          For example: {gap_list(row['examples'], row['count'])}"]
        lines += ['', 'Results', f"  {counted(outcome['standing'], 'result')} stand" +
                  (f" (the latest for gap {outcome['latest']})" if outcome['latest'] else '') + '.']
        if outcome['withdrawn_now']:
            lines.append(f"  {counted(outcome['withdrawn_now'], 'result')} withdrawn because the evidence behind it changed: "
                         f"{gap_list(outcome['withdrawn_gaps'])}; the next wake repeats {outcome['withdrawn_repeated_next_wake']} of them.")
        else:
            lines.append('  No result is withdrawn now.')
        if outcome['withdrawn_before_and_repeated']:
            lines.append(f"  {counted(outcome['withdrawn_before_and_repeated'], 'task')} had a result withdrawn earlier and done again "
                         f"({counted(outcome['repeats'], 'repeat')} in all).")
    changes = facts['changes']
    lines += ['', 'Since the last report']
    if not changes['compared']:
        lines.append(f"  Not compared: {changes['why']}.")
    else:
        said = []
        for row in changes['moved']:
            said.append(f"  {counted(row['count'], 'task')} moved from \"{row['from_meaning']}\" to \"{row['to_meaning']}\": {gap_list(row['examples'], row['count'])}.")
        for key, words in (('new_gaps', 'new gap'), ('removed_gaps', 'gap no longer in the ranking')):
            if changes[key]:
                said.append(f"  {counted(len(changes[key]), words)}: {gap_list(changes[key])}.")
        for key, words in (('new_parts', 'new part'), ('removed_parts', 'removed part'), ('changed_parts', 'part with new content')):
            if changes[key]:
                said.append(f"  {counted(len(changes[key]), words)}: {shown(changes[key])}.")
        if changes['new_results']:
            said.append(f"  {counted(len(changes['new_results']), 'new result')}: {gap_list(changes['new_results'])}.")
        for why in sorted({row['why'] for row in changes['withdrawn_results']}):
            gaps = [row['gap'] for row in changes['withdrawn_results'] if row['why'] == why]
            said.append(f"  {counted(len(gaps), 'result')} withdrawn because {why}: {gap_list(gaps)}.")
        lines += said or ['  Nothing changed.']
    return lines + ['', 'Native acceptance: not established.']


def configured_store(args):
    if args.config:
        raw = load_json(args.config)
        if not isinstance(raw.get('store'), str) or not Path(raw['store']).is_absolute():
            raise ValueError('the configured store must be an absolute path')
        return Path(raw['store']).resolve()
    return args.store.resolve() if args.store else None


def remembered_path(value, args, store):
    """The remembered report must not be written where reading has to leave every file unchanged."""
    roots = [store]
    raw = load_json(args.config)
    if 'intake' in raw:
        roots += list(GapIntake.settings(raw['intake']))
    if args.supervisor:
        roots.append(args.supervisor.resolve().parent)
    path = value.resolve()
    if path.is_dir():
        path = path / 'ProgressReport.json'
    for root in roots:
        if path == root or root in path.parents:
            raise ValueError(f'the remembered report must be kept outside {root}, because reading a store must not change it')
    if not path.parent.is_dir():
        raise ValueError(f'the folder for the remembered report does not exist: {path.parent}')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--config', type=Path, help='trusted GapProgress configuration')
    source.add_argument('--store', type=Path, help='existing GapProgress store (cached progress only)')
    parser.add_argument('--supervisor', type=Path, help='optional Supervisor.json')
    parser.add_argument('--exposure', type=Path, help='optional independent gate or freeze report')
    parser.add_argument('--register', type=Path, default=REGISTER)
    parser.add_argument('--limit', type=int, default=12, help='maximum blocked entries shown with --details')
    parser.add_argument('--remember', type=Path, help='file, or folder, outside the store that keeps this report so the next one can say what changed')
    parser.add_argument('--heartbeat-seconds', type=int, default=HEARTBEAT_SECONDS, help='age after which a supervisor heartbeat counts as old')
    parser.add_argument('--details', action='store_true', help='also print the technical status lines')
    parser.add_argument('--json', action='store_true', help='print full machine-readable report')
    args = parser.parse_args()
    if args.limit < 0:
        parser.error('--limit must not be negative')
    if args.heartbeat_seconds < 1:
        parser.error('--heartbeat-seconds must be positive')
    if args.remember and not args.config:
        parser.error('--remember needs --config')
    try:
        register, problems = validate(args.register)
        store = configured_store(args)
        remember = remembered_path(args.remember, args, store) if args.remember else None
        seen = {}
        try:
            with private_copy(store) if store else nullcontext() as copy:
                info = collect(args.config, store, args.supervisor, args.exposure, copy, seen, args.heartbeat_seconds)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error) as exc:
            seen['error'] = str(exc)
            info = {'status': 'unknown', 'reason': str(exc), 'running': [], 'last_verified_progress': None,
                    'queue_by_stage': 'unknown', 'blocked': [], 'next_action': 'unknown', 'discovery': 'unknown',
                    'accepted_capabilities': 0, 'exposure': 'unknown', 'supervisor': {'state': 'unknown'},
                    'native_acceptance': 'not_established'}
        result = {'register': {'path': str(args.register), 'items': len(register['items']), 'errors': problems}, 'pipeline': info}
        facts = None
        if args.config:
            try:
                facts, memo = progress(store, seen, info)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                facts, memo = {'schema_version': 1, 'store': str(store), 'available': False, 'reason': plain(exc),
                               'native_acceptance': 'not_established', 'accepted_capabilities': 0}, None
            facts['changes'] = remembered(remember, memo)
            result['report'] = facts
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            if facts:
                print('\n'.join(render(facts)))
                for problem in problems:
                    print('Register error:', problem)
            if args.details or not facts:
                print(f"Register: {len(register['items'])} items, {len(problems)} validation errors")
                for problem in problems:
                    print('  ERROR:', problem)
                print('Status:', info.get('status', 'unknown'), '|', info.get('reason') or info.get('source', 'unknown'))
                print('Work state:', info.get('work_state', 'unknown'), '| complete:', info.get('complete', False))
                print('Running:', json.dumps(info.get('running', []), ensure_ascii=False))
                print('Last verified progress:', json.dumps(info.get('last_verified_progress'), ensure_ascii=False))
                print('Queue by stage:', json.dumps(info.get('queue_by_stage', 'unknown'), ensure_ascii=False))
                print('Discovery:', json.dumps(info.get('discovery', 'unknown')), '| accepted capabilities:', info['accepted_capabilities'])
                print('Exposure:', json.dumps(info.get('exposure', 'unknown'), ensure_ascii=False))
                print('Supervisor:', json.dumps(info.get('supervisor', {'state': 'unknown'}), ensure_ascii=False))
                blocked = info.get('blocked', [])
                print(f'Blocked: {len(blocked)} (showing {min(len(blocked), args.limit)})')
                for row in blocked[:args.limit]:
                    print(' ', json.dumps({k: row.get(k, 'unknown') for k in ('rank', 'stage', 'owner', 'typed_owner', 'reason', 'attempts', 'next', 'evidence_paths')}, ensure_ascii=False))
                print('Next action:', json.dumps(info.get('next_action') or info.get('wait') or 'unknown', ensure_ascii=False))
                print('Native acceptance: not established')
        return 1 if problems else 3 if str(info.get('status', 'unknown')).startswith('unknown') else 0
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        print('pipeline status refused:', exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
