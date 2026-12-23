# SPDX-License-Identifier: MIT
"""Apply one stored read rule to its original part as a separate overlay, then report which gaps really closed."""
import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1]), str(HERE.parents[2])]
from GapKnowledge import Store
from GapProgress import atomic
from GapRanking import Compare, Rank
from NativeAcceptance.CompareDocument import SameValues
from RuleContract import load, reader_check, require
from RuleObserve import observe
from SourceConditions import KEYS, mismatch, survey
from WorkingFiles import Hash

BINDINGS = HERE / 'Bindings'
ENTRY = {'path', 'function', 'input'}
OUTPUTS = {'Overlay.json', 'BeforeRanking.json', 'AfterRanking.json'}


def bound(rule):
    path = BINDINGS / (rule['rule_id'] + '.json')
    require(path.is_file(), 'no reviewed binding for rule: ' + rule['rule_id'])
    raw = path.read_bytes()
    value = load(raw)
    require(set(value) == {'schema_version', 'rule_id', 'family', 'purpose', 'entry', 'owner', 'fields'} and value['schema_version'] == 1
            and set(value['entry']) == ENTRY and value['entry']['input'] == 'source_bytes', 'invalid binding')
    require(value['purpose'] == 'read', 'write bindings are held: a read rule is not evidence for writing')
    require((value['rule_id'], value['family']) == (rule['rule_id'], rule['family']), 'binding names another rule')
    require(value['entry']['path'] in {p['path'] for p in rule['implementation']}, 'binding entry point is not pinned by the rule')
    require({f['name']: f['unit'] for f in rule['fields']} == {k: v['unit'] for k, v in value['fields'].items()},
            'binding fields or units differ from the rule')
    return value, sha256(raw).hexdigest()


def owner(document, binding, observed):
    """The owner is the one feature whose source record contains every typed record the rule used."""
    names = {binding['owner']['provenance'], *(spec['provenance'] for spec in binding['fields'].values())}
    found = {containing(document, observed[name]) for name in names}
    require(len(found) == 1, 'rule fields belong to different features')
    index, = found
    step = document['feature_timeline']['$tuple'][index]
    require((step.get('definition') or {}).get('$type') == binding['owner']['definition'] and not step.get('suppressed'),
            'rule result belongs to another kind of feature')
    return index, step


def containing(document, proof):
    start = proof.get('record_offset', proof.get('parameter_offset'))
    end = proof.get('record_end', proof.get('parameter_end'))
    found = []
    for index, step in enumerate(document['feature_timeline']['$tuple']):
        spans = ((step.get('provenance') or {}).get('spans') or {}).get('$tuple') or []
        if any(s.get('record_kind') == 'feature-record' and s['stream'] == proof['stream']
               and s['offset'] <= start < end <= s['offset'] + s['length'] for s in spans):
            found.append(index)
    require(len(found) == 1, 'rule result does not bind to exactly one feature')
    return found[0]


def neutral(spec, value):
    if 'enum' in spec:
        require(str(value) in spec['values'], 'rule returned an unmapped code')
        return {'$enum': spec['enum'], 'value': spec['values'][str(value)]}
    if 'vector' in spec:
        require(len(value) == 3, 'rule returned another number of components')
        return dict(zip('xyz', value), **{'$type': spec['vector']})
    return {'$type': 'ParameterValue', 'kind': {'$enum': 'ValueKind', 'value': spec['parameter']},
            'unit': spec['document_unit'], 'value': value * spec['scale']}


def written(path):
    """True for the exact files a replay writes, at the exact depth it writes them."""
    parts = path.parts
    return (len(parts) == 1 and parts[0] in OUTPUTS
            or len(parts) == 3 and parts[0] in ('Before', 'After') and parts[2] in ('document.json', 'receipt.json'))


def clear(folder):
    """Remove an earlier overlay, but never a folder that holds anything else."""
    if folder.exists():
        require(folder.is_dir() and not folder.is_symlink()
                and all(written(p.relative_to(folder)) for p in folder.rglob('*') if p.is_symlink() or not p.is_dir()),
                'output folder holds other files: ' + str(folder))
        shutil.rmtree(folder)


def replay(args):
    raw = args.source.read_bytes()
    source_hash = sha256(raw).hexdigest()
    store, gate = Store(args.store), None
    try:
        rule = store.object(args.knowledge)
        def current():
            found, record = store.lookup(rule['family'], rule['conditions'], args.purpose, args.evidence_level)
            require(found == args.knowledge, 'store selects another record for this rule')
            return record
        rule = current()
        binding, binding_hash = bound(rule)
        index = json.loads((args.read / 'Documents.json').read_bytes())
        entries = [(k, v) for k, v in index['documents'].items() if v['sha256'] == source_hash]
        require(len(entries) == 1, 'finished read does not hold this exact source once')
        name, entry = entries[0]
        require(entry['strict'] is True and not entry['errors'] and entry['revision'] == rule['reader_revision'], 'finished read is not strict or uses another reader')
        document_raw = (args.read / entry['directory'] / 'document.json').read_bytes()
        require(sha256(document_raw).hexdigest() == entry['document'], 'finished document changed')
        document = json.loads(document_raw)

        observed = observe(rule, binding['entry'], args.source)
        sys.path.insert(0, str(Path(rule['reader_root']) / 'src'))
        position, step = owner(document, binding, observed)
        part, = survey(rule['reader_root'], [[str(args.source.resolve()), source_hash]])
        why = mismatch(rule['conditions'], part, step['attributes']['native_object_id'])
        require(why is None, 'the rule does not cover this part: ' + str(why))
        read_as = (document['source']['container_version'], document['metadata']['solidworks.part_text_properties']['archive_version'])
        require([str(v) for v in read_as] == [str(part['container_version']), str(part['generation'])],
                'the finished read states another container version or generation than its source')
        rows, filled = [], copy.deepcopy(document)
        for field, spec in sorted(binding['fields'].items()):
            value, existing = neutral(spec, observed[field]), step['definition'].get(spec['target'])
            state = 'added' if existing is None else 'agrees' if SameValues(existing, value) else 'conflict'
            if state == 'added':
                filled['feature_timeline']['$tuple'][position]['definition'][spec['target']] = value
            rows.append(dict(field=field, path=f"/feature_timeline/$tuple/{position}/definition/{spec['target']}", owner=step['id'],
                             value=value, reader_value=existing, state=state, provenance=observed[spec['provenance']]))
        conflicts = [r['field'] for r in rows if r['state'] == 'conflict']

        staging = args.output.with_name(args.output.name + '.partial')
        clear(staging)
        staging.mkdir(parents=True)
        overlay = dict(schema_version=1, source_sha256=source_hash, document_sha256=entry['document'], rule_id=rule['rule_id'],
                       knowledge_sha256=args.knowledge, binding_sha256=binding_hash, evidence_level=args.evidence_level,
                       fields=rows, conditions_shown_by_source=list(KEYS),
                       conditions_enforced_by_rule_only=sorted(set(rule['conditions']) - set(KEYS)), write_rule=False, native_acceptance='not_established')
        atomic(staging / 'Overlay.json', overlay)
        rankings = []
        for label, value in (('Before', document), ('After', filled)):
            folder = staging / label / entry['directory']
            folder.mkdir(parents=True)
            (folder / 'document.json').write_text(json.dumps(value, sort_keys=True), encoding='utf-8')
            row = dict(entry, document=Hash(folder / 'document.json'))
            atomic(folder / 'receipt.json', row)
            rankings.append(Rank({name: row}, {}, staging / label, entry['revision'], Hash))
            atomic(staging / (label + 'Ranking.json'), rankings[-1])
        require(source_hash in rankings[0]['parts'] and source_hash in rankings[1]['parts'], 'the original part could not be ranked again')
        change = Compare(*rankings)['parts'][source_hash]
        require(not change['refused'], 'gap comparison refused: ' + str(change['refused']))
        # Holding the store's lock until the result is published leaves no moment for a withdrawal in between.
        store.steady()
        gate = still(store, rule['rule_id'])
        current()
        reader_check(rule)
        require(args.source.read_bytes() == raw and (args.read / entry['directory'] / 'document.json').read_bytes() == document_raw, 'inputs changed during replay')
        report = dict(schema_version=1, status='contradicted' if conflicts else 'applied', source_sha256=source_hash,
                      knowledge_sha256=args.knowledge, rule_id=rule['rule_id'], evidence_level=args.evidence_level, conflicts=conflicts,
                      fields={r['field']: r['state'] for r in rows}, closed=change['closed'], added=change['added'], moved=change['moved'],
                      remaining=change['remaining'], evidence=[], write_rule=False, native_acceptance='not_established')
        marker = os.environ.get('RULE_REPLAY_TEST_BEFORE_PUBLISH')
        if marker:
            Path(marker).write_text('ready')
            while Path(marker).exists():
                time.sleep(.05)
        os.replace(staging, args.output)
        report['evidence'] = [dict(path=str(args.output / n), sha256=Hash(args.output / n)) for n in ('Overlay.json', 'BeforeRanking.json', 'AfterRanking.json')]
        report['evidence'].append(dict(path=str(BINDINGS / (rule['rule_id'] + '.json')), sha256=binding_hash))
        atomic(args.result, report)
        store.db.execute('COMMIT')
        return report
    finally:
        if gate is not None:
            gate.close()
        store.db.close()


def still(store, rule_id):
    """Hold a read lock on the gate's own history too, so no new verdict is published before this replay's result."""
    row = store.db.execute('SELECT history FROM gates WHERE rule_id=?', (rule_id,)).fetchone()
    require(row is not None, 'rule has no recorded gate history')
    db = sqlite3.connect(Path(row[0]).resolve().as_uri() + '?mode=rw', uri=True, timeout=30, isolation_level=None)
    db.execute('BEGIN')
    db.execute('SELECT 1 FROM history').fetchone()
    return db


def main():
    env = os.environ.get
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--source', type=Path, default=env('GAP_REPLAY_SOURCE'))
    parser.add_argument('--read', type=Path, default=env('GAP_REPLAY_READ'), help='Output folder of a finished strict read')
    parser.add_argument('--store', type=Path, default=env('GAP_REPLAY_STORE') and Path(env('GAP_REPLAY_STORE')) / 'Knowledge', help='knowledge store folder')
    parser.add_argument('--knowledge', default=env('GAP_REPLAY_KNOWLEDGE_SHA256'))
    parser.add_argument('--result', type=Path, default=env('GAP_REPLAY_RESULT'))
    parser.add_argument('--output', type=Path, help='new folder; default is Overlay beside the result')
    parser.add_argument('--evidence-level', choices=('blind', 'disclosed_disjoint'), default='blind')
    parser.add_argument('--purpose', choices=('read', 'write'), default='read')
    args = parser.parse_args()
    if any(v is None for v in (args.source, args.read, args.store, args.knowledge, args.result)):
        parser.error('source, read, store, knowledge and result are required')
    args.result = args.result.resolve()
    args.output = (args.output or args.result.with_name('Overlay')).resolve()
    # An earlier answer must not outlive a rerun that fails or is interrupted.
    args.result.unlink(missing_ok=True)
    clear(args.output)
    report = replay(args)
    print(json.dumps(report, sort_keys=True))
    return 2 if report['status'] == 'contradicted' else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        sys.exit('rule replay refused: ' + type(exc).__name__ + ': ' + str(exc)[:600])
