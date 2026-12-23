# SPDX-License-Identifier: MIT
"""Inspect the gap pipeline register and a retained controller without launching work."""
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
AUTOMATION = HERE.parents[2]
sys.path.insert(0, str(AUTOMATION))
from Processes import process_start
from Artifacts import Artifacts
from Records import digest
import GapProgress

REGISTER = ROOT / 're/automation/Planning/GapPipeline.json'
STATES = {'live_in_tree', 'implemented_disconnected', 'draft', 'missing',
          'blocked_on_windows', 'blocked_on_solidworks', 'blocked_on_evidence'}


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


def sessions(store):
    database = store / 'ledger.sqlite3'
    if not database.is_file() or database.is_symlink():
        raise ValueError('controller ledger missing or unsafe')
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True, timeout=.25) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute('SELECT * FROM gap_sessions').fetchall()
        return {row['job']: dict(row) for row in rows}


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


def queue_depth(store, selection, snapshot, blocked, uncertain):
    stages = {decision['gap']: decision.get('stage') or 'unknown' for decision in selection['decisions']}
    pin = digest({'ranking': snapshot['ranking_sha256'], 'selection': snapshot['selection_sha256']})
    database = (store / 'ledger.sqlite3').resolve()
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=.25) as db:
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


def supervisor_status(path):
    if not path:
        return {'state': 'unknown', 'reason': 'supervisor status not supplied'}
    status = load_json(path)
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
    return {'state': 'unknown (supervisor identity not recorded)',
            'workers': workers, 'evidence': str(path), 'attempts_evidence': str(attempts_path) if attempts_path.is_file() else None}


def collect(config, store, supervisor, exposure):
    info = {'status': 'unknown', 'running': [], 'last_verified_progress': None,
            'queue_by_stage': 'unknown', 'blocked': [], 'next_action': 'unknown',
            'discovery': 'unknown', 'accepted_capabilities': 0,
            'accepted_note': 'no capability acceptance gate verified; independent rule qualification is not native acceptance',
            'exposure': 'unknown (no exposure report supplied)', 'native_acceptance': 'not_established'}
    selection = None
    if config:
        try:
            cfg, paths, items, _, _ = GapProgress.reported(config)
        except GapProgress.EmptyIntake as exc:
            return dict(info, reason=str(exc), work_state='waiting', complete=False)
        store = paths['store']
        selection = load_json(paths['selection'])
        if not (store / 'ledger.sqlite3').is_file():
            info['reason'] = 'controller store not initialized; wake is required before current status'
        else:
            session_rows = sessions(store)
            report = GapProgress.status(store, items, cfg['workers'], paths['stop_marker'])
            info.update(report)
            info['source'] = 'current controller verification'
        raw = load_json(config)
        if 'intake' in raw:
            state = Path(raw['intake']['state'])
            info['intake'] = {'held': GapProgress.GapIntake.load(state / 'Current.json').get('held', {}),
                              'failure': GapProgress.GapIntake.load(state / 'Failure.json') or None}
    elif store:
        store = Path(store)
        session_rows = sessions(store)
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
    if 'report' in locals():
        live, uncertain = current_running(report, session_rows)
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
            info['queue_by_stage'] = {'states': queue_depth(store, selection, report['snapshot'], info['blocked'], uncertain),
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
    try:
        info['supervisor'] = supervisor_status(supervisor)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        info['supervisor'] = {'state': 'unknown', 'reason': str(exc)}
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


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--config', type=Path, help='trusted GapProgress configuration')
    source.add_argument('--store', type=Path, help='existing GapProgress store (cached progress only)')
    parser.add_argument('--supervisor', type=Path, help='optional Supervisor.json')
    parser.add_argument('--exposure', type=Path, help='optional independent gate or freeze report')
    parser.add_argument('--register', type=Path, default=REGISTER)
    parser.add_argument('--limit', type=int, default=12, help='maximum blocked entries shown in text')
    parser.add_argument('--json', action='store_true', help='print full machine-readable report')
    args = parser.parse_args()
    if args.limit < 0:
        parser.error('--limit must not be negative')
    try:
        register, problems = validate(args.register)
        try:
            info = collect(args.config, args.store, args.supervisor, args.exposure)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error) as exc:
            info = {'status': 'unknown', 'reason': str(exc), 'running': [], 'last_verified_progress': None,
                    'queue_by_stage': 'unknown', 'blocked': [], 'next_action': 'unknown', 'discovery': 'unknown',
                    'accepted_capabilities': 0, 'exposure': 'unknown', 'supervisor': {'state': 'unknown'},
                    'native_acceptance': 'not_established'}
        result = {'register': {'path': str(args.register), 'items': len(register['items']), 'errors': problems}, 'pipeline': info}
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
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
