# SPDX-License-Identifier: MIT
"""One supervisor wake of revision-bound, offline gap work."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
AUTOMATION = HERE.parents[2]
sys.path.insert(0, str(AUTOMATION))
from Ledger import Ledger
from Processes import finish_process, group_running, process_start, start_process, stop_orphan
from Records import StaleLease, canonical, digest
sys.path.insert(0, str(Path(__file__).resolve().parent))
import GapIntake

OFFLINE = frozenset({'retained_controls', 'investigate_reader', 'repair_tool', 'identify_class',
                     'design_decision', 'missing_primitive', 'incomplete_controls', 'irrelevant_contrast',
                     'retry_infrastructure'})
# A frozen rule can be evaluated on retained evidence while the capture for the same gap still waits for its owner.
RULE = 'offline_rule'
CAPTURE = frozenset({'executable', 'exposure_held'})
RERUNS = 3
# The shared ledger refuses more than 10000 jobs.
KEPT_JOBS = 8000


def gap_identity(decision, ranking, experiments, phase=None, worker=None, rule_key=None, rerun=None):
    """Identify work by what it depends on, so an unrelated new part does not repeat finished attempts."""
    recipe = decision.get('recipe')
    result = {'gap': decision['gap'], 'decision': decision['decision'], 'recipe': recipe, 'phase': phase,
            'reader_revision': ranking['reader_revision'], 'rule_sha256': ranking.get('rule_sha256'),
            'sources': sorted(decision['sources']), 'experiment': digest((experiments or {}).get(recipe) or {}),
            'worker': worker, 'evidence': digest({k: decision.get(k) for k in ('stage', 'reason', 'owner', 'field', 'usable_sources')})}
    if phase == RULE and rule_key and rule_key.startswith('stage:'):
        result['rule_key'] = rule_key
    if rerun:
        result['rerun'] = int(rerun)
    return result


def reruns(store):
    """The current generation of each attempt that was repeated or forgotten before."""
    database = Path(store) / 'ledger.sqlite3'
    if not database.is_file():
        return {}
    # Only a writable connection can roll back what a killed writer left behind.
    db = sqlite3.connect(database.resolve().as_uri() + '?mode=rw', uri=True, timeout=30)
    try:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='gap_reruns'").fetchone():
            return {}
        return dict(db.execute('SELECT base,count FROM gap_reruns'))
    finally:
        db.close()


class EmptyIntake(ValueError):
    pass


def read(path):
    return json.loads(Path(path).read_bytes())


def hash_file(path):
    h = sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def atomic(path, value):
    path = Path(path)
    temporary = path.with_name('.' + path.name + '.' + str(os.getpid()) + '.tmp')
    with temporary.open('w', encoding='utf-8') as target:
        json.dump(value, target, indent=2, sort_keys=True, ensure_ascii=False)
        target.write('\n')
        target.flush()
        os.fsync(target.fileno())
    try:
        for attempt in range(10):
            try:
                os.replace(temporary, path)
                break
            except OSError as error:
                if getattr(error, 'winerror', None) not in (32, 33):
                    raise
                if attempt == 9:
                    raise OSError(f'could not publish {path}: file remained locked after 10 attempts') from error
                time.sleep(.05 * (attempt + 1))
    finally:
        temporary.unlink(missing_ok=True)


def job_directory(parent, job, *, create=False, fresh=False):
    parent = Path(parent)
    legacy = parent / job
    if legacy.exists():
        if fresh:
            raise FileExistsError(f'job output already exists: {legacy}')
        return legacy
    short = parent / job[:24]
    created = False
    # An interrupted creation can only leave an empty folder, which carries no evidence.
    if short.is_dir() and not any(short.iterdir()):
        short.rmdir()
    if create and not short.exists():
        parent.mkdir(parents=True, exist_ok=True)
        staging = parent / ('.' + job[:24] + '.' + str(os.getpid()))
        staging.mkdir(exist_ok=True)
        (staging / 'identity.json').write_text(json.dumps({'job': job}) + '\n', encoding='utf-8')
        try:
            os.rename(staging, short)
            created = True
        except OSError:
            (staging / 'identity.json').unlink()
            staging.rmdir()
            if not short.exists():
                raise
    if short.exists() and read(short / 'identity.json') != {'job': job}:
        raise ValueError(f'job directory identity collision: {short}')
    if fresh and not created:
        raise FileExistsError(f'job output already exists: {short}')
    return short


def worker_pins(cfg):
    """A changed command, script or argument file is different work, even for the same gap."""
    named = [(k, v) for k, v in cfg['workers'].items()] + [((RULE, k), v) for k, v in cfg.get('rule_workers', {}).items()]
    return {k: digest([GapIntake.fingerprint(v, folders=False), GapIntake.dependencies(v)]) for k, v in named}


def rule_worker(decision, rules):
    if decision['decision'] in CAPTURE and decision.get('recipe') in rules:
        return decision['recipe']
    key = 'stage:' + str(decision.get('stage'))
    if decision['decision'] in OFFLINE | CAPTURE and decision.get('usable_sources') and key in rules:
        return key
    return None


def reported(config_path):
    """Inputs for a report. A failed intake must not present the batch before it as current."""
    result = inputs(config_path)
    if 'intake' in result[0]:
        failure = GapIntake.load(GapIntake.settings(result[0]['intake'])[1] / 'Failure.json')
        if failure:
            raise EmptyIntake('intake step failed: ' + failure['reason'])
    return result


def inputs(config_path):
    config_path = Path(config_path).resolve(strict=True)
    cfg = read(config_path)
    required = {'store', 'stop_marker', 'workers'}
    sources = {'intake'} if isinstance(cfg, dict) and 'intake' in cfg else {'selection', 'ranking'}
    if (not isinstance(cfg, dict) or not required | sources <= cfg.keys()
            or cfg.keys() - required - sources - {'timeout_seconds', 'rule_workers'}):
        raise ValueError('invalid gap progress configuration')
    given = ('store', 'stop_marker') + (() if 'intake' in cfg else ('selection', 'ranking'))
    if any(not isinstance(cfg[k], str) or not Path(cfg[k]).is_absolute() for k in given):
        raise ValueError('all configured paths must be absolute')
    paths = {k: Path(cfg[k]).resolve() for k in given}
    if 'intake' in cfg:
        batch = GapIntake.current(GapIntake.settings(cfg['intake'])[1])
        if batch is None:
            raise EmptyIntake('intake has no ranked batch yet')
        paths.update(selection=batch / 'Selection.json', ranking=batch / 'Ranking.json')
    workers = cfg['workers']
    if not isinstance(workers, dict) or not set(workers) <= OFFLINE:
        raise ValueError('workers must name offline decisions only')
    rules = cfg.get('rule_workers', {})
    if not isinstance(rules, dict) or any(not isinstance(k, str) or not k for k in rules):
        raise ValueError('rule_workers must map a recipe or stage to an offline command')
    for argv in (*workers.values(), *rules.values()):
        if not isinstance(argv, list) or not argv or any(not isinstance(v, str) or not v for v in argv):
            raise ValueError('each configured worker must be a nonempty argv')
        if not Path(argv[0]).is_absolute():
            raise ValueError('worker executable must be an absolute path')
    pins = worker_pins(cfg)
    timeout = cfg.get('timeout_seconds', 300)
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        raise ValueError('timeout_seconds must be between 1 and 3600')
    selection_bytes = paths['selection'].read_bytes()
    ranking_bytes = paths['ranking'].read_bytes()
    selection, ranking = json.loads(selection_bytes), json.loads(ranking_bytes)
    ranking_hash = sha256(ranking_bytes).hexdigest()
    selection_hash = sha256(selection_bytes).hexdigest()
    snapshot = digest({'ranking': ranking_hash, 'selection': selection_hash})
    if (selection.get('schema_version') != 1 or ranking.get('schema_version') != 1
            or selection.get('capture_authorized') is not False or ranking.get('capture_authorized') is not False
            or selection.get('ranking_sha256') != ranking_hash):
        raise ValueError('selection and ranking are not a matched, unauthorized capture snapshot')
    revision = ranking.get('reader_revision')
    if not isinstance(revision, str) or not revision:
        raise ValueError('ranking lacks a reader revision')
    if 'intake' in cfg and revision != cfg['intake']['reader']['revision']:
        raise EmptyIntake('intake batch predates the configured reader')
    decisions, ranked = selection['decisions'], ranking['ranked']
    if len(decisions) != len(ranked):
        raise ValueError('selection and ranking lengths differ')
    items = []
    seen = set()
    repeated = reruns(paths['store'])
    for index, (decision, gap) in enumerate(zip(decisions, ranked, strict=True)):
        sources = decision['sources']
        if (decision.get('capture_authorized') is not False or decision['gap'] != gap['gap']
                or not isinstance(sources, list) or len(set(sources)) != len(sources)
                or set(sources) != set(gap['sources'])
                or not isinstance(gap.get('usable_sources'), list)
                or decision.get('usable_sources') != gap['usable_sources']
                or not set(gap['usable_sources']) <= set(sources)
                or any(decision.get(k) != gap.get(k) for k in ('stage', 'reason', 'owner', 'files', 'designs', 'blocked'))
                or any(not isinstance(s, str) or len(s) != 64 or set(s) - set('0123456789abcdef') for s in sources)):
            raise ValueError('decision does not match its ranked gap and source hashes')
        phases = [(None, decision['decision'], decision['next'], pins.get(decision['decision']))]
        rule_key = rule_worker(decision, rules)
        if rule_key:
            phases.append((RULE, RULE, 'evaluate the frozen rule on retained evidence; capture stays with its owner',
                           pins[RULE, rule_key]))
        for phase, kind, following, worker in phases:
            basis = gap_identity(decision, ranking, selection.get('experiments'), phase, worker, rule_key)
            base = digest(basis)
            if repeated.get(base):
                basis = gap_identity(decision, ranking, selection.get('experiments'), phase, worker, rule_key, repeated[base])
            identity = digest(basis)
            if identity in seen:
                raise ValueError('duplicate gap identity')
            seen.add(identity)
            items.append({'id': 'gap-' + identity, 'base': base, 'rank': index, 'gap': decision['gap'], 'recipe': decision.get('recipe'),
                          'decision': kind, 'next': following, 'snapshot': snapshot, 'identity': basis,
                          'pins': {'ranking_sha256': ranking_hash, 'selection_sha256': selection_hash, 'reader_revision': revision}})
    pin = {'selection': selection_hash, 'ranking': ranking_hash,
           'config': hash_file(config_path), 'reader_revision': revision}
    return cfg, paths, items, pin, config_path


def retire(ledger, current, incoming):
    """Forget jobs of earlier rankings: never started ones at once, finished ones only when the ledger fills up.

    Attempt folders and stored objects stay, so a forgotten attempt whose ranking returns gets a new identity and folder.
    """
    ledger.db.execute('CREATE TABLE IF NOT EXISTS gap_reruns (base TEXT PRIMARY KEY, count INTEGER NOT NULL, repeats INTEGER NOT NULL DEFAULT 0)')
    busy = {r[0] for r in ledger.db.execute("SELECT job FROM gap_sessions WHERE phase<>'published'")}
    old = [r for r in ledger.db.execute("SELECT id,state,attempts,length(CAST(definition AS BLOB)) AS size FROM jobs WHERE kind LIKE 'gap.%' ORDER BY created,id")
           if r['id'] not in current and r['id'] not in busy and r['state'] != 'running']
    total = ledger.db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0]
    unused = [r for r in old if not r['attempts'] and r['state'] == 'queued']
    finished = [r for r in old if r['attempts']]
    excess = total - len(unused) + incoming - KEPT_JOBS
    for row in unused + finished:
        if row['attempts'] and excess <= 0:
            break
        known = ledger.db.execute('SELECT identity FROM gap_items WHERE id=?', (row['id'],)).fetchone()
        ledger.db.execute('SAVEPOINT retire')
        try:
            for table, column in (('dependencies', 'job_id'), ('job_inputs', 'job_id'), ('job_resources', 'job_id'), ('dirty', 'job_id'),
                                  ('attempts', 'job_id'), ('gap_sessions', 'job'), ('gap_items', 'id'), ('jobs', 'id')):
                ledger.db.execute(f'DELETE FROM {table} WHERE {column}=?', (row['id'],))
        except sqlite3.IntegrityError:
            # Another part of the controller still refers to this job.
            ledger.db.execute('ROLLBACK TO retire')
            ledger.db.execute('RELEASE retire')
            continue
        ledger.db.execute('RELEASE retire')
        excess -= bool(row['attempts'])
        if row['attempts'] and known:
            identity = json.loads(known['identity'])
            count = (identity.pop('rerun', None) or 0) + 1
            ledger.db.execute('INSERT INTO gap_reruns(base,count) VALUES (?,?) ON CONFLICT(base) DO UPDATE SET count=max(count,excluded.count)', (digest(identity), count))
        ledger.db.execute("UPDATE settings SET value=value-1 WHERE key='job_count'")
        ledger.db.execute("UPDATE settings SET value=value-? WHERE key='definition_bytes'", (row['size'],))


def repeats(ledger, item):
    row = ledger.db.execute('SELECT repeats FROM gap_reruns WHERE base=?', (item['base'],)).fetchone()
    return row[0] if row else 0


def repeat_changed(ledger, items):
    """Give a finished attempt a new, bounded one when the evidence it relied on has changed since."""
    changed = False
    for item in items:
        row = ledger.db.execute("SELECT * FROM jobs WHERE id=? AND state='completed'", (item['id'],)).fetchone()
        if row is None or repeats(ledger, item) >= RERUNS or intact(ledger, row):
            continue
        ledger.db.execute('INSERT INTO gap_reruns VALUES (?,1,1) ON CONFLICT(base) DO UPDATE SET count=count+1,repeats=repeats+1', (item['base'],))
        changed = True
    return changed


def intact(ledger, row):
    try:
        ledger.verify_job(row)
        attempt = json.loads(ledger.db.execute('SELECT pin FROM gap_sessions WHERE job=?', (row['id'],)).fetchone()['pin'])
        ledger.verify_object(attempt['selection'])
        ledger.verify_object(attempt['ranking'])
        verify_result(read(ledger.objects.path(row['result'])), row['id'])
        return True
    except (OSError, ValueError, TypeError, KeyError):
        return False


def initialize(ledger, items):
    ledger.db.execute('CREATE TABLE IF NOT EXISTS gap_items (id TEXT PRIMARY KEY, snapshot TEXT NOT NULL, '
                      'rank INTEGER NOT NULL, decision TEXT NOT NULL, identity TEXT NOT NULL)')
    ledger.db.executemany('INSERT OR REPLACE INTO gap_items VALUES (?,?,?,?,?)',
                          [(item['id'], item['snapshot'], item['rank'], item['decision'], canonical(item['identity']))
                           for item in items])
    ledger.db.execute('CREATE TABLE IF NOT EXISTS gap_sessions (job TEXT PRIMARY KEY, owner_pid INTEGER NOT NULL, '
                      'owner_start TEXT NOT NULL, token TEXT NOT NULL, phase TEXT NOT NULL, '
                      'pid INTEGER, process_start TEXT, job_object TEXT, result TEXT, pin TEXT NOT NULL)')
    specs = [{'id': item['id'], 'kind': 'gap.' + item['id'][4:36] + '.' + item['decision'], 'inputs': {},
              'rule_version': 'gap-progress-v2', 'tool_version': 'gap-progress-v2',
              'options': {}, 'max_attempts': 1,
              'lease_seconds': 3600, 'timeout_seconds': 3600}
             for item in items if item['decision'] in OFFLINE | {RULE}]
    retire(ledger, {item['id'] for item in items}, len(specs))
    if specs:
        ledger.submit_many(specs)


def verify_result(result, job):
    if (not isinstance(result, dict) or set(result) != {'job', 'outcome', 'reason', 'evidence'}
            or result['job'] != job or result['outcome'] not in ('completed', 'waiting_evidence', 'rejected')
            or not isinstance(result['reason'], str) or not 1 <= len(result['reason']) <= 2048
            or not isinstance(result['evidence'], list)):
        raise ValueError('invalid worker result')
    if result['outcome'] == 'completed' and not result['evidence']:
        raise ValueError('completed result requires evidence')
    for evidence in result['evidence']:
        if (not isinstance(evidence, dict) or set(evidence) != {'path', 'sha256'}
                or not Path(evidence['path']).is_absolute()
                or hash_file(evidence['path']) != evidence['sha256']):
            raise ValueError('evidence missing or changed')
    return result


def checkpoint(folder, stage):
    if folder is not None:
        path = Path(folder)
        path.mkdir(parents=True, exist_ok=True)
        (path / stage).write_text('reached', encoding='utf-8')
        while not (path / (stage + '.continue')).exists():
            time.sleep(.05)


def settle(ledger, session, pin):
    result = json.loads(session['result']) if session['result'] else None
    if result is not None:
        try:
            if json.loads(session['pin']) != pin:
                raise ValueError('selection, ranking, reader or settings changed during the attempt')
            ledger.verify_object(pin['selection'])
            ledger.verify_object(pin['ranking'])
            verify_result(result, session['job'])
        except (ValueError, OSError, TypeError, KeyError) as error:
            result = {'job': session['job'], 'outcome': 'waiting_evidence',
                      'reason': 'result invalidated: ' + str(error)[:1900], 'evidence': []}
    else:
        result = {'job': session['job'], 'outcome': 'waiting_evidence',
                  'reason': 'interrupted before a verified result; inspect the attempt before retry', 'evidence': []}
    try:
        ledger.finish(session['job'], session['token'], result['outcome'], None, result['reason'], result_record=result)
    except StaleLease:
        ledger.refresh()
    ledger.db.execute("UPDATE gap_sessions SET phase='settled',result=?,token='' WHERE job=?",
                      (canonical(result), session['job']))


def recover(store, pin):
    with Ledger(store) as ledger:
        rows = ledger.db.execute("SELECT * FROM gap_sessions WHERE phase<>'published'").fetchall()
        for session in rows:
            if session['phase'] != 'settled':
                if process_start(session['owner_pid'], live=True) == session['owner_start']:
                    return {'condition': 'another gap wake is running', 'resume': 'wake after the recorded process exits'}
                pid, started = session['pid'], session['process_start']
                if pid and started:
                    observed = process_start(pid)
                    if observed == started:
                        if not stop_orphan(pid, started, 2, session['job_object']):
                            raise OSError('orphan worker could not be stopped')
                    elif sys.platform != 'win32' and group_running(pid):
                        raise OSError('orphan group remains but its leader identity cannot be verified')
                settle(ledger, session, pin)
    return None


def reason(item, row, workers):
    decision = item['decision']
    if decision in CAPTURE:
        return 'native owner admission and capture required; selection does not authorize capture'
    if decision not in OFFLINE | {RULE}:
        return 'decision requires new evidence or an owner: ' + item['next']
    if row and row['state'] in ('waiting_evidence', 'rejected', 'failed'):
        return row['reason'] or 'attempt held for inspection'
    if decision != RULE and decision not in workers:
        return 'configure an allowlisted offline worker for ' + decision
    return None


def status(store, items, workers, stop_marker, busy=None, open_ledger=Ledger, by_item=None):
    """open_ledger lets a reader work on a private copy; by_item, when given, receives the state of every item."""
    with open_ledger(store) as ledger:
        ledger.refresh()
        jobs = {r['id']: dict(r) for r in ledger.db.execute("SELECT * FROM jobs WHERE kind LIKE 'gap.%'")}
        sessions = {r['job']: dict(r) for r in ledger.db.execute('SELECT * FROM gap_sessions')}
        ended = {r['job_id']: r['ended'] for r in ledger.db.execute('SELECT job_id,MAX(ended) AS ended FROM attempts GROUP BY job_id')}
        counts, states, blocked, running, completed, next_item, repeat = Counter(), Counter(), [], [], [], None, None
        for item in items:
            row = jobs.get(item['id'])
            state = row['state'] if row else 'waiting_owner'
            why = reason(item, row, workers)
            if row and row['state'] == 'queued' and why:
                state = 'waiting_configuration'
            counts[item['decision']] += 1
            entry = dict({k: v for k, v in item.items() if k not in ('identity', 'pins', 'base')},
                         state=state, attempts=row['attempts'] if row else 0)
            attempt_dir = job_directory(Path(store) / 'gap-attempts', item['id'])
            entry['evidence_paths'] = [str(p) for p in (attempt_dir / 'worker.log', attempt_dir / 'result.json') if p.is_file()]
            if row and row['receipt']:
                entry['evidence_paths'].append(str(ledger.objects.path(row['receipt'])))
            session = sessions.get(item['id'])
            if session and session['result']:
                entry['evidence'] = json.loads(session['result']).get('evidence', [])
            if row and row['state'] == 'running':
                running.append(entry)
            elif row and row['state'] == 'completed':
                if intact(ledger, row):
                    completed.append((ended.get(item['id']) or 0, entry))
                else:
                    state = entry['state'] = 'evidence_changed'
                    if repeats(ledger, item) < RERUNS:
                        entry['reason'] = 'completed evidence missing or changed; the next wake repeats it'
                        repeat = repeat or entry
                    else:
                        entry['reason'] = f'completed evidence changed again after {RERUNS} repeats; inspect what changes it'
                    blocked.append(entry)
            elif why:
                entry['reason'] = why
                blocked.append(entry)
            elif state == 'queued' and next_item is None:
                next_item = entry
            states[state] += 1
            if by_item is not None:
                by_item[item['id']] = state
        # A repeat is a reason to wake, or a drained supervisor would wait for a new part with a withdrawn result.
        next_item = next_item or repeat
        stopped = Path(stop_marker).exists()
        if not busy and next_item and not running:
            count = ledger.db.execute("SELECT COUNT(*) FROM jobs WHERE state='running'").fetchone()[0]
            maximum = ledger.db.execute("SELECT value FROM settings WHERE key='max_running'").fetchone()[0]
            if count >= maximum:
                busy = {'condition': 'controller concurrency limit', 'resume': 'wake after a running controller job settles'}
        if stopped:
            wait = {'condition': 'stop marker exists', 'resume': 'remove the stop marker after owner approval'}
        elif busy or running:
            wait = busy or {'condition': 'an offline attempt is running', 'resume': 'wake after the recorded process exits'}
        elif next_item:
            wait = None
        elif blocked:
            wait = {'condition': 'no eligible offline action; items are held or need a worker or native owner',
                    'resume': 'provide the listed evidence or owner action, configure a worker, or import a new ranking'}
        else:
            wait = {'condition': 'offline work is finished but no capability is qualified',
                    'resume': 'import a new ranking or provide independent qualification evidence'}
        return {'status': 'stopped' if stopped else 'waiting' if wait else 'ready',
                'snapshot': items[0]['pins'] if items else None,
                'wait': wait, 'running': running, 'last_verified_progress': max(completed, key=lambda value: value[0])[1] if completed else None,
                'counts_by_decision': dict(counts), 'counts_by_state': dict(states), 'blocked': blocked,
                'next_action': next_item, 'discovery': {'verified_results': len(completed)},
                'accepted_capabilities': 0, 'native_acceptance': 'not_established'}


def publish(store, items, workers, marker, busy=None):
    report = status(store, items, workers, marker, busy)
    atomic(Path(store) / 'GapProgress.json', report)
    with Ledger(store) as ledger:
        ledger.db.execute("UPDATE gap_sessions SET phase='published' WHERE phase='settled'")
    return report


def wake(config_path, checkpoint_dir=None):
    raw = read(config_path)
    if not isinstance(raw, dict) or 'intake' not in raw:
        return advance(config_path, checkpoint_dir)
    state = GapIntake.settings(raw['intake'])[1]
    store, marker = Path(raw['store']).resolve(), Path(raw['stop_marker']).resolve()
    waiting = lambda condition, resume: {'condition': condition, 'resume': resume}
    try:
        with GapIntake.owner(state):
            try:
                cfg, paths, items, pin, _ = inputs(config_path)
            except EmptyIntake:
                items = []
                with Ledger(store, create=True, max_running=1) as ledger:
                    initialize(ledger, items)
            else:
                # Settle an interrupted attempt against the batch it used before a new batch replaces it.
                busy = prepare(store, paths, items, pin)
                if busy:
                    return publish(store, items, cfg['workers'], marker, busy)
            if marker.exists():
                return publish(store, items, raw['workers'], marker)
            try:
                batch = GapIntake.refresh(raw['intake'], atomic)
            except GapIntake.IntakeHeld as error:
                return publish(store, [], raw['workers'], marker, waiting('intake step failed: ' + str(error), 'fix the cause and change the intake, or remove Failure.json from its state folder'))
            if batch is None:
                return publish(store, [], raw['workers'], marker, waiting('intake folder holds no readable part', 'add a part to the intake folder'))
            return advance(config_path, checkpoint_dir)
    except BlockingIOError as error:
        raise ValueError(str(error)) from error


def prepare(store, paths, items, pin):
    with Ledger(store, create=True, max_running=1) as ledger:
        for name in ('selection', 'ranking'):
            if ledger.objects.put_file(paths[name]) != pin[name]:
                raise ValueError(name + ' changed during import')
        initialize(ledger, items)
    return recover(store, pin)


def advance(config_path, checkpoint_dir=None):
    cfg, paths, items, pin, config_path = inputs(config_path)
    store = paths['store']
    busy = prepare(store, paths, items, pin)
    if busy or paths['stop_marker'].exists():
        return publish(store, items, cfg['workers'], paths['stop_marker'], busy)
    with Ledger(store) as ledger:
        changed = repeat_changed(ledger, items)
    if changed:
        items = inputs(config_path)[2]
        with Ledger(store) as ledger:
            initialize(ledger, items)
    publish(store, items, cfg['workers'], paths['stop_marker'])
    if inputs(config_path)[3] != pin:
        raise ValueError('selection, ranking or settings changed before admission; wake again')
    with Ledger(store) as ledger:
        active = ledger.db.execute("SELECT 1 FROM gap_sessions WHERE phase<>'published'").fetchone()
        if active:
            busy = {'condition': 'another gap wake is running', 'resume': 'wake after the recorded process exits'}
            claim = None
        else:
            ledger.refresh()
            rows = {row['id']: row for row in ledger.db.execute(
                "SELECT id,kind,state FROM jobs WHERE kind LIKE 'gap.%'")}
            chosen = next((rows[item['id']] for item in items
                           if (item['decision'] in cfg['workers'] or item['decision'] == RULE) and item['id'] in rows
                           and rows[item['id']]['state'] == 'queued'), None)
            if chosen is None:
                claim = None
            else:
                ledger.pool('gap-progress', [chosen['kind']])
                claim = ledger.claim('gap-progress', 'gap-progress')
                if claim['job'] is None:
                    busy = {'condition': 'controller: ' + claim['reason'],
                            'resume': 'wake after controller capacity or job prerequisites change'}
                    claim = None
            if claim is not None:
                started = process_start(os.getpid(), live=True)
                if not started:
                    raise ValueError('cannot establish wake process identity')
                ledger.db.execute('INSERT OR REPLACE INTO gap_sessions '
                                  '(job,owner_pid,owner_start,token,phase,pin) VALUES (?,?,?,?,?,?)',
                                  (claim['job']['id'], os.getpid(), started, claim['lease_token'], 'claimed', canonical(pin)))
    if claim is None:
        return publish(store, items, cfg['workers'], paths['stop_marker'], busy)
    checkpoint(checkpoint_dir, 'claim')
    job = claim['job']['id']
    item = next(i for i in items if i['id'] == job)
    rule_key = item['identity'].get('rule_key') or item.get('recipe')
    argv = cfg['rule_workers'][rule_key] if item['decision'] == RULE else cfg['workers'][item['decision']]
    folder = job_directory(store / 'gap-attempts', job, create=True)
    result_path = folder / 'result.json'
    result_path.unlink(missing_ok=True)
    from Artifacts import Artifacts
    objects = Artifacts(store)
    env = dict(os.environ, PYTHONUTF8='1', GAP_JOB=job, GAP_INDEX=str(item['rank']), GAP_PHASE=item['identity']['phase'] or '', GAP_WORKER=item['identity']['worker'] or '', GAP_RULE_KEY=rule_key or '', GAP_RERUN=str(item['identity'].get('rerun') or ''),
               GAP_SELECTION=str(objects.path(pin['selection'])), GAP_RANKING=str(objects.path(pin['ranking'])),
               GAP_RESULT=str(result_path))
    process = None
    gate = None
    started = None
    ended_by = None
    try:
        if paths['stop_marker'].exists():
            raise ValueError('stop marker appeared before worker launch')
        with (folder / 'worker.log').open('ab') as log:
            process, gate = start_process(argv, str(config_path.parent), env, log, log)
            started = process_start(process.pid, live=True)
            if not started:
                raise OSError('cannot establish worker process identity')
            with Ledger(store) as ledger:
                ledger.db.execute('UPDATE gap_sessions SET pid=?,process_start=?,job_object=? WHERE job=?',
                                  (process.pid, started, getattr(process, 'job_name', None), job))
            if inputs(config_path)[3] != pin or paths['stop_marker'].exists():
                raise ValueError('selection, ranking, settings or stop marker changed before launch')
            if sys.platform == 'win32':
                process.resume()
            else:
                os.write(gate, b'x')
                os.close(gate)
                gate = None
            checkpoint(checkpoint_dir, 'started')
            # Fixed once, then measured by a clock that no time correction can move.
            allowed, begun = min(claim['deadline'] - .5 - time.time(), cfg.get('timeout_seconds', 300)), time.monotonic()
            finished = None
            while finished is None:
                finished = finish_process(process)
                if finished is None:
                    if paths['stop_marker'].exists():
                        ended_by = 'the stop marker appeared during the attempt'
                    elif time.monotonic() - begun >= allowed:
                        ended_by = f'offline worker passed its {allowed:.0f} second limit'
                    if ended_by:
                        if not stop_orphan(process.pid, started, 2, getattr(process, 'job_name', None)):
                            raise OSError('worker could not be stopped')
                        finished = finish_process(process)
                        break
                    time.sleep(.1)
        if ended_by:
            raise ValueError(ended_by)
        if not finished or finished['exit_status'] != 0 or finished['signal'] is not None:
            raise ValueError('offline worker did not exit successfully: ' + json.dumps({k: (finished or {}).get(k) for k in ('exit_status', 'signal')}))
        result = verify_result(read(result_path), job)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result = {'job': job, 'outcome': 'waiting_evidence', 'reason': str(error)[:2048] or type(error).__name__, 'evidence': []}
    finally:
        if gate is not None:
            os.close(gate)
        if process is not None and started and process_start(process.pid, live=True) == started:
            if not stop_orphan(process.pid, started, 2, getattr(process, 'job_name', None)):
                raise OSError('worker could not be stopped')
        if process is not None and sys.platform == 'win32':
            process.close()
    with Ledger(store) as ledger:
        ledger.db.execute("UPDATE gap_sessions SET phase='result',result=? WHERE job=?", (canonical(result), job))
    checkpoint(checkpoint_dir, 'result')
    current_cfg, current_paths, current_items, current, _ = inputs(config_path)
    with Ledger(store) as ledger:
        session = ledger.db.execute('SELECT * FROM gap_sessions WHERE job=?', (job,)).fetchone()
        settle(ledger, session, current)
        if current_paths['store'] == store:
            initialize(ledger, current_items)
    checkpoint(checkpoint_dir, 'settlement')
    if current_paths['store'] != store:
        raise ValueError('controller store changed during the attempt; inspect the previous store')
    return publish(store, current_items, current_cfg['workers'], current_paths['stop_marker'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--checkpoint-dir', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('command', choices=('wake', 'status'))
    args = parser.parse_args()
    try:
        if args.command == 'wake':
            report = wake(args.config, args.checkpoint_dir)
        else:
            why = None
            try:
                cfg, paths, items, _, _ = reported(args.config)
            except EmptyIntake as error:
                why = str(error)
                cfg, items = read(args.config), []
                paths = {k: Path(cfg[k]).resolve() for k in ('store', 'stop_marker')}
            with Ledger(paths['store'], create=True, max_running=1) as ledger:
                initialize(ledger, items)
            report = status(paths['store'], items, cfg['workers'], paths['stop_marker'],
                            {'condition': why, 'resume': 'fix the cause if one is named, then wake the controller'} if why else None)
            if 'intake' in cfg:
                # The report describes the last ranked batch, which the folder may already have left behind.
                report['intake_changed_since_batch'] = GapIntake.pending(cfg['intake'])
        print(json.dumps(report, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        print('gap progress refused: ' + str(error), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
