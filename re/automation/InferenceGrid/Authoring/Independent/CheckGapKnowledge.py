# SPDX-License-Identifier: MIT
"""Exercise the knowledge CLI at real process boundaries against a finished retained read."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
TOOL = HERE / 'GapKnowledge.py'
READER_REV = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    return path


def pin(path, role=None):
    value = {'path': str(path), 'sha256': sha(path if path.is_absolute() else ROOT / path)}
    if role:
        value['role'] = role
    return value


def command(store, *args, expected=0, contains=None):
    result = subprocess.run([sys.executable, '-B', str(TOOL), '--store', str(store), *map(str, args)], cwd=ROOT, capture_output=True, text=True)
    combined = result.stdout + result.stderr
    if result.returncode != expected or contains is not None and contains not in combined:
        raise RuntimeError(f"command {args} exit {result.returncode}: {combined[:2000]}")
    print(f"{args[0]}: exit={result.returncode}" + (f' {contains}' if contains else ''), flush=True)
    return json.loads(result.stdout) if result.stdout else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--reads', type=Path, default=Path('/tmp/full2/Output'))
    parser.add_argument('--reader-root', type=Path, default=Path('/tmp/reader753'))
    args = parser.parse_args()
    out = args.output.absolute()
    out.mkdir(parents=True, exist_ok=False)
    capture = ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325/receipt.json'
    capture_hashes = {r['sha256'] for r in json.loads(capture.read_bytes())['native_files']}
    docs = json.loads((args.reads / 'Documents.json').read_bytes())['documents']
    if isinstance(docs, dict):
        docs = docs.values()
    row = next(r for r in docs if r['sha256'] in capture_hashes and r['strict'] and not r['errors'])
    read = args.reads / row['directory']
    doc = json.loads((read / 'document.json').read_bytes())
    extrusion = next(f for f in doc['feature_timeline']['$tuple'] if (f.get('definition') or {}).get('$type') == 'ExtrusionFeature')
    anchor = next(f for f in doc['feature_timeline']['$tuple'] if ((f.get('definition') or {}).get('object_data') or {}).get('native_class') == 'moCommentsFolder_c')
    files = [HERE / 'RetainedExtrusion.py', HERE / 'ClassIdentity.py', HERE / 'GapRanking.py', ROOT / 're/automation/ReaderEvidence.py', ROOT / 're/automation/Records.py']
    files += list((ROOT / 're/automation/NativeAcceptance').glob('*.py'))
    implementation = [pin(p.relative_to(ROOT)) for p in sorted(files)]
    reader_file = Path('src/convert/adapters/solidworks/Container/Container.py')
    reader_pin = {'path': str(reader_file), 'sha256': sha(args.reader_root / reader_file)}
    synthetic_source = out / 'SyntheticSource.bin'; synthetic_source.write_bytes(b'synthetic source')
    synthetic_measurement = out / 'SyntheticMeasurement.bin'; synthetic_measurement.write_bytes(b'synthetic measurement')
    def synthetic_evaluation(role, lineage):
        value = {'schema_version': 1, 'rule_id': 'synthetic-fixture', 'family': 'synthetic',
                 'rule_sha256': implementation[0]['sha256'], 'implementation': implementation,
                 'reader_revision': READER_REV, 'role': role, 'lineage': lineage,
                 'rows': [{'source_sha256': sha(synthetic_source), 'measurement_sha256': sha(synthetic_measurement),
                           'source_path': str(synthetic_source), 'measurement_path': str(synthetic_measurement),
                           'field': 'synthetic', 'predicted': 1, 'measured': 1, 'matched': True, 'reason': None}],
                 'roster': [sha(synthetic_source)], 'publication': False, 'native_acceptance': 'not_established'}
        if role == 'validation':
            value['validation_evidence'] = 'blind'
        return value
    evaluations = []
    for name in ('P03', 'P04'):
        converted = out / ('Converted' + name)
        result = subprocess.run([sys.executable, '-B', str(HERE / 'RuleGate.py'), 'convert-retained',
                                 '--report', str(ROOT / 're/automation/Acceptance/RetainedExtrusion' / (name + '.json')),
                                 '--output', str(converted), '--reader-root', str(args.reader_root)], capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError('retained training conversion failed: ' + result.stderr)
        evaluations.append(pin(converted / 'Training.json', 'training'))
    base = {'schema_version': 1, 'rule_id': 'retained-extrusion', 'family': 'extrusion',
            'statement': 'Candidate comparison of decoded rectangular extrusion direction and operation against disclosed P03/P04 controls.',
            'status': 'candidate', 'fields': [{'name': 'direction-and-operation', 'type': 'comparison', 'unit': 'mm', 'encoding': 'neutral-document'}],
            'conditions': {'container_version': doc['source']['container_version'], 'generation': doc['metadata']['solidworks.part_text_properties']['archive_version'], 'native_class': 'unresolved', 'schema': 'unresolved'},
            'implementation': implementation, 'reader_revision': READER_REV, 'reader_root': str(args.reader_root.resolve()), 'reader_files': [reader_pin],
            'evaluations': evaluations, 'counterexamples': [], 'uncertainty': ['Disclosed controls are training, not independent validation; native class and schema unresolved.'], 'write_rule': False,
            'dependencies': [], 'entry_point': {'path': str((HERE / 'RetainedExtrusion.py').relative_to(ROOT)), 'function': 'predict', 'arguments': ['$document', 'reader', None]}}
    candidate = save(out / 'Candidate.json', base)
    store = out / 'Store'
    identity = command(store, 'add', candidate)['sha256']
    assert identity == sha(candidate)
    conditions = save(out / 'Conditions.json', base['conditions'])
    command(store, 'lookup', 'extrusion', conditions, expected=1, contains='candidate not validated')
    command(store, 'use', 'extrusion', read, '--feature-id', extrusion['id'], expected=1, contains='candidate not validated')
    command(store, 'lookup', 'extrusion', conditions, '--purpose', 'write', expected=1, contains='cannot be returned for writing')
    command(store, 'check', expected=2, contains='candidate not validated')
    command(store, 'add', save(out / 'UnsupportedVersion.json', dict(base, schema_version=2)), expected=1, contains='unsupported knowledge schema version')
    command(store, 'show', identity)
    # This deliberately artificial anchor and verdict demonstrate plumbing, not qualification.
    synthetic = dict(base, rule_id='synthetic-extrusion', family='synthetic-extrusion',
                     conditions={'container_version': doc['source']['container_version'], 'generation': base['conditions']['generation'], 'native_class': 'moCommentsFolder_c', 'schema': 1},
                     uncertainty=['SYNTHETIC demonstration only: folder anchor and verdict do not validate extrusion semantics.'])
    synthetic_file = save(out / 'SyntheticCandidate.json', synthetic)
    synthetic_hash = command(store, 'add', synthetic_file)['sha256']
    evidence = out / 'SyntheticEvidence.json'
    evidence_value = synthetic_evaluation('validation', 'synthetic-validation')
    save(evidence, evidence_value)
    verdict = {'schema_version': 1, 'rule_id': synthetic['rule_id'], 'knowledge_sha256': synthetic_hash, 'verdict': 'validated',
               'reasons': ['SYNTHETIC plumbing demonstration, not a RuleGate result'], 'evaluations': evaluations + [pin(evidence, 'validation')], 'write_rule': False, 'evidence_level': 'blind'}
    disclosed = dict(synthetic, rule_id='synthetic-disclosed', family='synthetic-disclosed')
    disclosed_file = save(out / 'DisclosedCandidate.json', disclosed)
    disclosed_hash = command(store, 'add', disclosed_file)['sha256']
    disclosed_verdict = dict(verdict, rule_id=disclosed['rule_id'], knowledge_sha256=disclosed_hash, evidence_level='disclosed_disjoint')
    disclosed_evaluation = synthetic_evaluation('validation', 'disclosed-validation')
    disclosed_evaluation['validation_evidence'] = 'disclosed_disjoint'
    disclosed_pin = pin(save(out / 'DisclosedEvaluation.json', disclosed_evaluation), 'validation')
    understated = dict(disclosed_verdict, evidence_level='blind', evaluations=evaluations + [disclosed_pin])
    command(store, 'apply', save(out / 'UnderstatedVerdict.json', understated), expected=1, contains='blind verdict conflicts with disclosed validation')
    command(store, 'apply', save(out / 'DisclosedVerdict.json', disclosed_verdict))
    disclosed_conditions = save(out / 'DisclosedConditions.json', disclosed['conditions'])
    command(store, 'lookup', disclosed['family'], disclosed_conditions, expected=1, contains='disclosed-disjoint validation requires explicit acceptance')
    command(store, 'lookup', disclosed['family'], disclosed_conditions, '--evidence-level', 'disclosed_disjoint')
    command(store, 'lookup', disclosed['family'], disclosed_conditions, '--evidence-level', 'disclosed_disjoint', '--purpose', 'write', expected=1, contains='cannot be returned for writing')
    unresolved_store = out / 'UnresolvedSyntheticStore'
    command(unresolved_store, 'add', candidate)
    unresolved_verdict = dict(verdict, rule_id=base['rule_id'], knowledge_sha256=identity, reasons=['SYNTHETIC test only, not validation'])
    command(unresolved_store, 'apply', save(out / 'UnresolvedSYNTHETICVerdict.json', unresolved_verdict))
    command(unresolved_store, 'lookup', base['family'], conditions, expected=1, contains='unresolved condition:')
    verdict_file = save(out / 'SYNTHETIC-Verdict.json', verdict)
    command(store, 'apply', verdict_file)
    synthetic_conditions = save(out / 'SyntheticConditions.json', synthetic['conditions'])
    command(store, 'lookup', synthetic['family'], synthetic_conditions)
    result = command(store, 'use', synthetic['family'], read, '--feature-id', anchor['id'])
    assert result['result']['features'] and result['write_rule'] is False
    print('synthetic use: pinned comparator returned prediction; NOT validation', flush=True)
    command(store, 'use', synthetic['family'], read, '--feature-id', extrusion['id'], expected=1, contains='native class/schema unresolved')
    bad = dict(synthetic['conditions'], generation=synthetic['conditions']['generation'] + 1)
    command(store, 'lookup', synthetic['family'], save(out / 'Unsupported.json', bad), expected=1, contains='unsupported conditions')
    invalid = dict(verdict, write_rule=True)
    command(store, 'apply', save(out / 'InvalidVerdict.json', invalid), expected=1, contains='invalid verdict or write authorization')
    command(store, 'apply', save(out / 'UnexpectedVerdictField.json', dict(verdict, extra=True)), expected=1, contains='invalid verdict fields')
    command(store, 'lookup', synthetic['family'], save(out / 'MissingCondition.json', {'generation': 19000}), expected=1, contains='missing required lookup conditions')
    held = dict(synthetic, rule_id='synthetic-held', family='synthetic-held')
    held_hash = command(store, 'add', save(out / 'Held.json', held))['sha256']
    command(store, 'apply', save(out / 'HeldVerdict.json', dict(verdict, rule_id=held['rule_id'], knowledge_sha256=held_hash, verdict='held', evaluations=[], evidence_level='none')))
    command(store, 'lookup', held['family'], synthetic_conditions, expected=1, contains='held rule')
    counterexample = dict(synthetic, rule_id='synthetic-counterexample', family='synthetic-counterexample', counterexamples=['synthetic contradictory observation'])
    counter_hash = command(store, 'add', save(out / 'Counterexample.json', counterexample))['sha256']
    command(store, 'apply', save(out / 'CounterexampleVerdict.json', dict(verdict, rule_id=counterexample['rule_id'], knowledge_sha256=counter_hash)))
    command(store, 'lookup', counterexample['family'], synthetic_conditions, expected=1, contains='recorded counterexamples for rule')
    bad_implementation = dict(synthetic, rule_id='changed-implementation', family='changed-implementation', implementation=[dict(implementation[0], sha256='0'*64)] + implementation[1:])
    bad_hash = command(store, 'add', save(out / 'ChangedImplementation.json', bad_implementation))['sha256']
    command(store, 'apply', save(out / 'ChangedImplementationVerdict.json', dict(verdict, rule_id=bad_implementation['rule_id'], knowledge_sha256=bad_hash)))
    command(store, 'lookup', bad_implementation['family'], synthetic_conditions, expected=1, contains='implementation changed')
    bad_reader = dict(synthetic, rule_id='changed-reader', family='changed-reader', reader_files=[dict(reader_pin, sha256='0'*64)])
    bad_hash = command(store, 'add', save(out / 'ChangedReader.json', bad_reader))['sha256']
    command(store, 'apply', save(out / 'ChangedReaderVerdict.json', dict(verdict, rule_id=bad_reader['rule_id'], knowledge_sha256=bad_hash)))
    command(store, 'lookup', bad_reader['family'], synthetic_conditions, expected=1, contains='reader file changed')
    independent_validation = pin(save(out / 'IndependentValidation.json', synthetic_evaluation('validation', 'independent-validation')), 'validation')
    dependent = dict(synthetic, rule_id='synthetic-dependent', family='synthetic-dependent', dependencies=[{'rule_id': synthetic['rule_id'], 'knowledge_sha256': synthetic_hash}])
    dep_hash = command(store, 'add', save(out / 'Dependent.json', dependent))['sha256']
    dep_verdict = dict(verdict, rule_id=dependent['rule_id'], knowledge_sha256=dep_hash, evaluations=evaluations + [independent_validation])
    command(store, 'apply', save(out / 'DependentVerdict.json', dep_verdict))
    leaf = dict(synthetic, rule_id='synthetic-leaf', family='synthetic-leaf', dependencies=[{'rule_id': dependent['rule_id'], 'knowledge_sha256': dep_hash}])
    leaf_hash = command(store, 'add', save(out / 'Leaf.json', leaf))['sha256']
    command(store, 'apply', save(out / 'LeafVerdict.json', dict(verdict, rule_id=leaf['rule_id'], knowledge_sha256=leaf_hash, evaluations=evaluations + [independent_validation])))
    command(store, 'lookup', leaf['family'], synthetic_conditions)
    incompatible = dict(dependent, rule_id='incompatible-dependent', family='incompatible-dependent', conditions=bad)
    incompatible_hash = command(store, 'add', save(out / 'Incompatible.json', incompatible))['sha256']
    command(store, 'apply', save(out / 'IncompatibleVerdict.json', dict(dep_verdict, rule_id=incompatible['rule_id'], knowledge_sha256=incompatible_hash)))
    command(store, 'lookup', incompatible['family'], out / 'Unsupported.json', expected=1, contains='dependency condition differs: generation')
    evidence.write_text('changed\n')
    command(store, 'lookup', leaf['family'], synthetic_conditions, expected=1, contains='dependency synthetic-dependent invalid: dependency synthetic-extrusion invalid: verdict evaluation changed')
    save(evidence, evidence_value)
    contradicted = dict(verdict, verdict='contradicted', reasons=['synthetic contradiction'], evaluations=[], evidence_level='none')
    command(store, 'apply', save(out / 'Contradicted.json', contradicted))
    evidence.unlink()
    command(store, 'lookup', leaf['family'], synthetic_conditions, expected=1, contains='dependency synthetic-dependent invalid: dependency synthetic-extrusion invalid: contradicted rule')
    conflicting = dict(synthetic, statement='A conflicting synthetic record')
    command(store, 'add', save(out / 'Conflict.json', conflicting))
    command(store, 'lookup', synthetic['family'], synthetic_conditions, expected=1, contains='contradictory records for rule_id')
    # A trigger pauses the actual put transaction after object insertion, before its index insertion.
    crash_store = out / 'CrashStore'
    command(crash_store, 'check')
    script = '''import os,sqlite3,sys,time\nsys.path.insert(0,sys.argv[1])\nfrom GapKnowledge import Store\ns=Store(__import__('pathlib').Path(sys.argv[2]))\ndef pause():\n print('OBJECT INSERTED',flush=True); time.sleep(120); return 0\ns.db.create_function('pause',0,pause)\ns.db.execute('CREATE TRIGGER pause_index AFTER INSERT ON objects BEGIN SELECT pause(); END')\ns.put(open(sys.argv[3],'rb').read(),'candidate')\n'''
    process = subprocess.Popen([sys.executable, '-B', '-c', script, str(HERE), str(crash_store), str(candidate)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert process.stdout.readline().strip() == 'OBJECT INSERTED'
    process.kill(); process.wait(timeout=10)
    with sqlite3.connect(crash_store / 'Knowledge.sqlite3') as db:
        assert db.execute('select count(*) from objects').fetchone()[0] == 0
        assert db.execute('select count(*) from candidates').fetchone()[0] == 0
        assert db.execute('pragma integrity_check').fetchone()[0] == 'ok'
        db.execute('DROP TRIGGER pause_index')
    command(crash_store, 'add', candidate)
    print('SIGKILL after object insertion: transaction rolled back; retry succeeded', flush=True)
    parallel = out / 'ParallelStore'
    command(parallel, 'check')
    procs = [subprocess.Popen([sys.executable, '-B', str(TOOL), '--store', str(parallel), 'add', str(candidate)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
    for proc in procs:
        stdout, stderr = proc.communicate(timeout=60)
        assert proc.returncode == 0 and json.loads(stdout)['sha256'] == identity, stderr
    with sqlite3.connect(parallel / 'Knowledge.sqlite3') as db:
        assert db.execute('select count(*) from objects').fetchone()[0] == 1
        assert db.execute('select count(*) from candidates').fetchone()[0] == 1
        assert db.execute('pragma integrity_check').fetchone()[0] == 'ok'
    print('four concurrent adds: one complete object and index, integrity ok', flush=True)
    print('real read:', read, 'extrusion feature:', extrusion['id'], 'synthetic anchor:', anchor['id'], flush=True)
    print('SYNTHETIC verdict only; native acceptance not established', flush=True)


if __name__ == '__main__':
    main()
