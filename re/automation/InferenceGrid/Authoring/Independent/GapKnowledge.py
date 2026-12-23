# SPDX-License-Identifier: MIT
"""Immutable, fail-closed research knowledge; verdicts do not establish native acceptance."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
from RuleContract import unresolved, CONDITIONS, HEX, REV, NAME, require, sha, load, text, scalar, pins, record, verdict, evaluation, pinned_bytes, reader_check


def enforce_gate(raw, decision):
    """A stored verdict is only a claim, so repeat every gate check on the candidate's own evidence."""
    from RuleGate import assess
    candidate = load(raw)
    key = lambda items: {(e['path'], e['sha256'], e['role']) for e in items}
    require(key(candidate['evaluations']) == key(decision['evaluations']), 'verdict evaluations differ from the candidate')
    result = assess(None, None, None, [], lambda *_: None, record_bytes=raw)
    require(result['status'] == 'validated', 'gate checks refuse this rule: ' + '; '.join(result['reasons'])[:600])
    require(result['evidence_level'] == decision['evidence_level'], 'verdict evidence level differs from the gate')


def enforce_current(history, decision):
    """A verdict counts only while it is still the gate's latest published answer."""
    from RuleGate import versions
    require(history is not None, 'verdict has no recorded gate history; rerun the rule chain')
    try:
        published = versions(Path(history))
    except (OSError, sqlite3.Error) as exc:
        raise ValueError('gate history unavailable: ' + str(exc)) from exc
    require(published and published[-1].get('exchange') == decision, 'verdict is not the latest gate result')


def path_for(base, path):
    p = Path(path)
    return p if p.is_absolute() else base / p


def check_pins(items, base, label):
    for item in items:
        path = path_for(base, item['path'])
        try:
            actual = sha(path.read_bytes())
        except OSError as exc:
            raise ValueError(f'{label} missing: {path}: {exc.strerror}') from exc
        require(actual == item['sha256'], f'{label} changed: {path}')


def check_evaluations(items, evidence_level):
    levels = set()
    for item in items:
        path = path_for(ROOT, item['path'])
        raw = path.read_bytes()
        require(sha(raw) == item['sha256'], 'verdict evaluation changed: ' + str(path))
        ev = evaluation(load(raw))
        for entry in ev.get('harness_and_dependencies', []):
            pinned_bytes(entry['path'], entry['sha256'], ROOT)
        for name in ('manifest', 'case_metadata_manifest'):
            if name in ev:
                pinned_bytes(ev[name]['path'], ev[name]['sha256'], ROOT)
        require(ev['role'] == item['role'], 'verdict evaluation role differs')
        if ev['role'] == 'validation':
            levels.add(ev['validation_evidence'])
        for row in ev['rows']:
            pinned_bytes(row['source_path'], row['source_sha256'], ROOT)
            if row['measurement_path'] is not None:
                pinned_bytes(row['measurement_path'], row['measurement_sha256'], ROOT)
    require(levels, 'validated verdict lacks validation evidence')
    require(evidence_level != 'blind' or levels == {'blind'}, 'blind verdict conflicts with disclosed validation')



class Store:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(directory / 'Knowledge.sqlite3', timeout=600, isolation_level=None)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.execute('PRAGMA journal_mode=DELETE')
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS objects (hash TEXT PRIMARY KEY, raw BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS candidates (hash TEXT PRIMARY KEY REFERENCES objects(hash), rule_id TEXT NOT NULL, family TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS verdicts (hash TEXT PRIMARY KEY REFERENCES objects(hash), knowledge_hash TEXT NOT NULL REFERENCES candidates(hash), decision TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS pending (rule_id TEXT PRIMARY KEY, operation TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS gates (rule_id TEXT PRIMARY KEY, history TEXT NOT NULL);''')

    def suspend(self, rule_id, operation):
        """Refuse lookups of a rule from before its new evaluation starts until that verdict is stored."""
        self.db.execute('INSERT OR REPLACE INTO pending VALUES (?, ?)', (rule_id, operation))

    def put(self, raw, kind, operation=None, gate=None):
        data = record(load(raw)) if kind == 'candidate' else verdict(load(raw))
        identity = sha(raw)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if kind == 'verdict':
                row = self.db.execute('SELECT rule_id FROM candidates WHERE hash=?', (data['knowledge_sha256'],)).fetchone()
                require(row is not None and row[0] == data['rule_id'], 'verdict does not name an existing candidate and rule_id')
                if data['verdict'] == 'validated':
                    candidate = self.object(data['knowledge_sha256'])
                    required = {(e['path'], e['sha256'], e['role']) for e in candidate['evaluations']}
                    require(required <= {(e['path'], e['sha256'], e['role']) for e in data['evaluations']}, 'verdict omits candidate evaluation')
                    check_evaluations(data['evaluations'], data['evidence_level'])
                    enforce_gate(self.raw(data['knowledge_sha256']), data)
                    history = str((gate / 'GateHistory.sqlite3').resolve()) if gate else None
                    enforce_current(history, data)
                    self.db.execute('INSERT OR REPLACE INTO gates VALUES (?, ?)', (data['rule_id'], history))
            self.db.execute('INSERT OR IGNORE INTO objects VALUES (?, ?)', (identity, raw))
            require(self.db.execute('SELECT raw FROM objects WHERE hash=?', (identity,)).fetchone()[0] == raw, 'object hash collision')
            if kind == 'candidate':
                self.db.execute('INSERT OR IGNORE INTO candidates VALUES (?, ?, ?)', (identity, data['rule_id'], data['family']))
            else:
                self.db.execute('INSERT OR IGNORE INTO verdicts VALUES (?, ?, ?)', (identity, data['knowledge_sha256'], data['verdict']))
                self.db.execute('DELETE FROM pending WHERE rule_id=? AND operation=?', (data['rule_id'], operation))
            self.db.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            raise
        return identity

    def raw(self, identity):
        row = self.db.execute('SELECT raw FROM objects WHERE hash=?', (identity,)).fetchone()
        require(row is not None, 'missing knowledge object: ' + identity)
        require(sha(row[0]) == identity, 'corrupt knowledge object: ' + identity)
        return row[0]

    def object(self, identity):
        return load(self.raw(identity))

    def verify(self, identity, active=None, evidence_level="blind"):
        active = set() if active is None else active
        require(identity not in active, 'cyclic knowledge dependency: ' + identity)
        active = active | {identity}
        row = self.db.execute('SELECT rule_id, family FROM candidates WHERE hash=?', (identity,)).fetchone()
        require(row is not None, 'missing dependency: ' + identity)
        rule = record(self.object(identity))
        require(row == (rule['rule_id'], rule['family']), 'candidate index does not match object')
        require(self.db.execute('SELECT 1 FROM pending WHERE rule_id=?', (rule['rule_id'],)).fetchone() is None,
                'unfinished evaluation for rule: ' + rule['rule_id'])
        siblings = self.db.execute('SELECT hash FROM candidates WHERE rule_id=?', (rule['rule_id'],)).fetchall()
        require(len(siblings) == 1, 'contradictory records for rule_id: ' + rule['rule_id'])
        decisions = self.db.execute('SELECT hash, decision FROM verdicts WHERE knowledge_hash=?', (identity,)).fetchall()
        require(decisions, 'candidate not validated: ' + rule['rule_id'])
        verified_decisions = []
        for vh, status in decisions:
            v = verdict(self.object(vh))
            require(v['knowledge_sha256'] == identity and v['rule_id'] == rule['rule_id'] and v['verdict'] == status, 'verdict index does not match object')
            verified_decisions.append(v)
        decisions = verified_decisions
        statuses = {v['verdict'] for v in decisions}
        require('contradicted' not in statuses, 'contradicted rule: ' + rule['rule_id'])
        require('held' not in statuses, 'held rule: ' + rule['rule_id'])
        require(statuses == {'validated'}, 'candidate not validated: ' + rule['rule_id'])
        require(all(v['evidence_level'] == 'blind' or evidence_level == 'disclosed_disjoint' for v in decisions), 'disclosed-disjoint validation requires explicit acceptance')
        for v in decisions:
            required = {(e['path'], e['sha256'], e['role']) for e in rule['evaluations']}
            require(required <= {(e['path'], e['sha256'], e['role']) for e in v['evaluations']}, 'verdict omits candidate evaluation')
            check_evaluations(v['evaluations'], v['evidence_level'])
        require(not rule['counterexamples'], 'recorded counterexamples for rule: ' + rule['rule_id'])
        for key, value in rule['conditions'].items():
            require(not unresolved(value), 'unresolved condition: ' + key)
        check_pins(rule['implementation'], ROOT, 'implementation')
        check_pins(rule['evaluations'], ROOT, 'evaluation')
        reader_check(rule)
        for v in decisions:
            enforce_gate(self.raw(identity), v)
        history = self.db.execute('SELECT history FROM gates WHERE rule_id=?', (rule['rule_id'],)).fetchone()
        for v in decisions:
            enforce_current(history[0] if history else None, v)
        for dep in rule.get('dependencies', []):
            try:
                child = self.verify(dep['knowledge_sha256'], active, evidence_level)
                require(child['rule_id'] == dep['rule_id'], 'dependency rule_id mismatch')
                for key, value in child['conditions'].items():
                    require(key in rule['conditions'] and type(rule['conditions'][key]) is type(value) and rule['conditions'][key] == value, 'dependency condition differs: ' + key)
            except ValueError as exc:
                raise ValueError(f"dependency {dep['rule_id']} invalid: {exc}") from exc
        return rule

    def family(self, family):
        rows = self.db.execute('SELECT hash FROM candidates WHERE family=? ORDER BY hash', (family,)).fetchall()
        require(rows, 'no candidate for family: ' + family)
        return [r[0] for r in rows]

    def closed(self, identity):
        rule = self.object(identity)
        pending = self.db.execute('SELECT 1 FROM pending WHERE rule_id=?', (rule['rule_id'],)).fetchone()
        decisions = {r[0] for r in self.db.execute('SELECT decision FROM verdicts WHERE knowledge_hash=?', (identity,))}
        return pending is None and bool(decisions) and 'validated' not in decisions

    def steady(self):
        """Hold a read lock: other readers go on, but no change can be committed until this ends."""
        self.db.execute('BEGIN')
        self.db.execute('SELECT 1 FROM objects LIMIT 1').fetchone()

    def lookup(self, family, conditions, purpose='read', evidence_level='blind'):
        """Answer from one state of the store, so a withdrawal during the checks waits or is seen."""
        if self.db.in_transaction:
            return self.find(family, conditions, purpose, evidence_level)
        self.steady()
        try:
            return self.find(family, conditions, purpose, evidence_level)
        finally:
            self.db.execute('ROLLBACK')

    def find(self, family, conditions, purpose, evidence_level):
        require(purpose == 'read', 'read rule cannot be returned for writing')
        require(evidence_level in ('blind', 'disclosed_disjoint'), 'invalid requested evidence level')
        require(isinstance(conditions, dict) and CONDITIONS <= conditions.keys(), 'missing required lookup conditions')
        matches = []
        differences = []
        for identity in self.family(family):
            rule = record(self.object(identity))
            # A listed condition also admits one of its values, which is what a real part shows.
            same = lambda a, b: type(a) is type(b) and a == b
            mismatches = [k for k, v in rule['conditions'].items() if k not in conditions or not (
                same(conditions[k], v) or isinstance(v, list) and any(same(conditions[k], x) for x in v))]
            if not mismatches:
                matches.append(identity)
            else:
                differences.extend(f"{key}: expected {rule['conditions'][key]!r}, got {conditions.get(key, '<missing>')!r}" for key in mismatches)
        require(matches, 'unsupported conditions for family ' + family + ': ' + '; '.join(differences))
        if len(matches) > 1:
            ids = [self.object(h)['rule_id'] for h in matches]
            if len(set(ids)) != len(ids):
                raise ValueError('contradictory records for rule_id: ' + next(x for x in ids if ids.count(x) > 1))
            # A rule whose every verdict is held or contradicted can never be returned, so it is no rival to its successor.
            open_rules = [h for h in matches if not self.closed(h)]
            if len(open_rules) > 1:
                raise ValueError('ambiguous matching rules for family: ' + family)
            matches = open_rules or matches[:1]
        return matches[0], self.verify(matches[0], evidence_level=evidence_level)


def use(store, family, folder, feature_id, evidence_level="blind"):
    ids = store.family(family)
    require(len(ids) == 1, 'use requires exactly one family candidate; select a narrower family')
    rule = store.verify(ids[0], evidence_level=evidence_level)
    require(set(rule['conditions']) == CONDITIONS, 'use cannot derive extra conditions from a finished read')
    require('entry_point' in rule, 'no declared read entry point')
    resolver = (HERE.relative_to(ROOT) / 'ClassIdentity.py').as_posix()
    require(resolver in {p['path'] for p in rule['implementation']}, 'class resolver is not pinned')
    receipt_raw = (folder / 'receipt.json').read_bytes()
    receipt = load(receipt_raw)
    doc_raw = (folder / 'document.json').read_bytes()
    require(receipt['strict'] is True and not receipt['errors'] and receipt['revision'] == rule['reader_revision'], 'finished read is not strict or reader revision differs')
    require(sha(doc_raw) == receipt['document'], 'finished document changed')
    doc = load(doc_raw)
    source = Path(receipt['source'])
    raw = source.read_bytes()
    require(sha(raw) == receipt['sha256'] == doc['source']['sha256'], 'finished source changed')
    features = [f for f in doc['feature_timeline']['$tuple'] if f['id'] == feature_id]
    require(len(features) == 1, 'feature id not found or ambiguous')
    feature = features[0]
    spans = [s for s in feature['provenance']['spans']['$tuple'] if s.get('record_kind') == 'feature-record']
    require(len(spans) == 1, 'feature record span missing or ambiguous')
    sys.path.insert(0, str(Path(rule['reader_root']) / 'src'))
    sys.path.insert(0, str(HERE))
    before_modules = set(sys.modules)
    from ClassIdentity import identify_class
    resolved = identify_class(raw, feature['attributes']['native_object_id'], spans[0])
    require(resolved['status'] == 'identified', 'native class/schema unresolved: ' + str(resolved.get('reason')))
    conditions = {'container_version': doc['source']['container_version'], 'generation': doc['metadata'].get('solidworks.part_text_properties', {}).get('archive_version'), 'native_class': resolved['native_class'], 'schema': resolved['schema']}
    _, rule = store.lookup(family, conditions, evidence_level=evidence_level)
    entry = rule['entry_point']
    spec = importlib.util.spec_from_file_location('_gap_implementation', ROOT / entry['path'])
    require(spec is not None and spec.loader is not None, 'cannot load implementation')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    function = getattr(module, entry['function'])
    require(callable(function), 'entry point is not callable')
    args = [doc if x == '$document' else x for x in entry['arguments']]
    result = function(*args)
    implementation_pins = {p['path'] for p in rule['implementation']}
    for name in set(sys.modules) - before_modules:
        module_file = getattr(sys.modules.get(name), '__file__', None)
        if not module_file:
            continue
        module_path = Path(module_file).resolve()
        if module_path.is_relative_to(ROOT):
            relative = module_path.relative_to(ROOT).as_posix()
            require(relative in implementation_pins, 'un-pinned imported implementation: ' + relative)
    store.lookup(family, conditions, evidence_level=evidence_level)
    require((folder / 'receipt.json').read_bytes() == receipt_raw and (folder / 'document.json').read_bytes() == doc_raw and source.read_bytes() == raw, 'finished read changed during use')
    return {'rule_id': rule['rule_id'], 'knowledge_sha256': ids[0], 'conditions': conditions, 'result': result, 'write_rule': False, 'native_acceptance': 'not_established'}


def main():
    p = argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--store', required=True, type=Path)
    sub = p.add_subparsers(dest='command', required=True)
    for name in ('add', 'apply'):
        command = sub.add_parser(name)
        command.add_argument('file', type=Path)
        if name == 'apply':
            command.add_argument('--gate-store', type=Path, help='gate store that published this verdict, required for a validated one')
    lookup = sub.add_parser('lookup'); lookup.add_argument('family'); lookup.add_argument('conditions', type=Path); lookup.add_argument('--purpose', choices=('read', 'write'), default='read')
    lookup.add_argument('--evidence-level', choices=('blind', 'disclosed_disjoint'), default='blind')
    show = sub.add_parser('show'); show.add_argument('knowledge_sha256')
    sub.add_parser('check')
    use_cmd = sub.add_parser('use'); use_cmd.add_argument('family'); use_cmd.add_argument('read', type=Path); use_cmd.add_argument('--feature-id', required=True)
    use_cmd.add_argument('--evidence-level', choices=('blind', 'disclosed_disjoint'), default='blind')
    args = p.parse_args()
    store = Store(args.store)
    try:
        if args.command not in ('add', 'apply'):
            store.db.execute('BEGIN IMMEDIATE')
        if args.command in ('add', 'apply'):
            result = {'sha256': store.put(args.file.read_bytes(), 'candidate' if args.command == 'add' else 'verdict', gate=getattr(args, 'gate_store', None))}
        elif args.command == 'show':
            require(store.db.execute('SELECT 1 FROM candidates WHERE hash=?', (args.knowledge_sha256,)).fetchone() is not None, 'unknown candidate')
            result = {'knowledge_sha256': args.knowledge_sha256, 'record': store.object(args.knowledge_sha256), 'verdicts': [store.object(r[0]) for r in store.db.execute('SELECT hash FROM verdicts WHERE knowledge_hash=? ORDER BY hash', (args.knowledge_sha256,))]}
        elif args.command == 'lookup':
            identity, rule = store.lookup(args.family, load(args.conditions.read_bytes()), args.purpose, args.evidence_level)
            result = {'knowledge_sha256': identity, 'record': rule, 'effective_status': 'validated'}
            if rule.get('claimed_repairs'):
                result['repair_credit'] = 'not established by lookup; see the gate history'
        elif args.command == 'use':
            result = use(store, args.family, args.read, args.feature_id, args.evidence_level)
        else:
            require(store.db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'knowledge database integrity check failed')
            require(not store.db.execute('PRAGMA foreign_key_check').fetchall(), 'knowledge index foreign key check failed')
            require(not store.db.execute('SELECT hash FROM objects WHERE hash NOT IN (SELECT hash FROM candidates UNION SELECT hash FROM verdicts)').fetchall(), 'unindexed knowledge object')
            result = []
            for (identity,) in store.db.execute('SELECT hash FROM candidates ORDER BY hash'):
                try:
                    rule = store.verify(identity); result.append({'sha256': identity, 'rule_id': rule['rule_id'], 'status': 'validated'})
                except ValueError as exc:
                    result.append({'sha256': identity, 'status': 'refused', 'reason': str(exc)})
        if args.command not in ('add', 'apply'):
            store.db.execute('COMMIT')
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0 if args.command != 'check' or all(x['status'] == 'validated' for x in result) else 2
    finally:
        store.db.close()


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, IndexError, sqlite3.Error, ImportError) as exc:
        sys.exit('knowledge refused: ' + str(exc))
