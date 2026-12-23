# SPDX-License-Identifier: MIT
"""Exercise the knowledge CLI at real process boundaries against a finished retained read."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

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
    # The gate reads the claimed conditions from each original, so the synthetic sources must be real parts.
    original = (capture.parent / next(r['file'] for r in json.loads(capture.read_bytes())['native_files'] if r['sha256'] == row['sha256'])).read_bytes()
    read = args.reads / row['directory']
    doc = json.loads((read / 'document.json').read_bytes())
    extrusion = next(f for f in doc['feature_timeline']['$tuple'] if (f.get('definition') or {}).get('$type') == 'ExtrusionFeature')
    anchor = next(f for f in doc['feature_timeline']['$tuple'] if ((f.get('definition') or {}).get('object_data') or {}).get('native_class') == 'moCommentsFolder_c')
    files = [HERE / 'RetainedExtrusion.py', HERE / 'ClassIdentity.py', HERE / 'GapRanking.py', ROOT / 're/automation/ReaderEvidence.py', ROOT / 're/automation/Records.py']
    files += list((ROOT / 're/automation/NativeAcceptance').glob('*.py'))
    implementation = [pin(p.relative_to(ROOT)) for p in sorted(files)]
    reader_file = Path('src/convert/adapters/solidworks/Container/Container.py')
    reader_pin = {'path': str(reader_file), 'sha256': sha(args.reader_root / reader_file)}
    def qualified(rule, level='blind'):
        """Give a synthetic rule its own complete evidence, so the real gate decides its verdict."""
        folder = out / ('Evidence-' + rule['rule_id'])
        folder.mkdir()
        pins = []
        for role in ('training', 'validation', 'negative'):
            source, measurement = folder / (role + '-source.bin'), folder / (role + '-measurement.bin')
            source.write_bytes(original + (rule['rule_id'] + role).encode()); measurement.write_bytes(b'synthetic measurement')
            value = {'schema_version': 1, 'rule_id': rule['rule_id'], 'family': rule['family'],
                     'rule_sha256': hashlib.sha256(json.dumps(rule['implementation'], sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
                     'implementation': rule['implementation'], 'reader_revision': READER_REV, 'role': role, 'lineage': 'synthetic-' + role,
                     'rows': [{'source_sha256': sha(source), 'measurement_sha256': sha(measurement),
                               'source_path': str(source), 'measurement_path': str(measurement), 'field': 'direction-and-operation',
                               'predicted': 3 if role != 'training' else 1, 'measured': 3 if role == 'validation' else 1, 'matched': True, 'reason': None}],
                     'roster': [sha(source)], 'publication': False, 'native_acceptance': 'not_established'}
            if role == 'validation':
                value['validation_evidence'] = level
            pins.append(pin(save(folder / (role + '.json'), value), role))
        return dict(rule, evaluations=pins)
    def approve(rule, identity, level='blind'):
        return {'schema_version': 1, 'rule_id': rule['rule_id'], 'knowledge_sha256': identity, 'verdict': 'validated',
                'reasons': ['SYNTHETIC plumbing demonstration, not a RuleGate result'], 'evaluations': rule['evaluations'],
                'write_rule': False, 'evidence_level': level}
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
    def approved(rule, rule_file, name):
        """Obtain the verdict from the real gate and store it with that gate's history."""
        gate = out / ('Gate-' + rule['rule_id'])
        result = subprocess.run([sys.executable, '-B', str(HERE / 'RuleGate.py'), 'evaluate', '--record', str(rule_file), '--store', str(gate)],
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        file = save(out / name, json.loads(result.stdout)['exchange'])
        command(store, 'apply', file, expected=1, contains='no recorded gate history')
        command(store, 'apply', file, '--gate-store', gate)
        return gate
    synthetic = qualified(dict(base, rule_id='synthetic-extrusion', family='synthetic-extrusion',
                     conditions={'container_version': doc['source']['container_version'], 'generation': base['conditions']['generation'], 'native_class': 'moCommentsFolder_c', 'schema': 1},
                     uncertainty=['SYNTHETIC demonstration only: folder anchor and verdict do not validate extrusion semantics.']))
    synthetic_file = save(out / 'SyntheticCandidate.json', synthetic)
    synthetic_hash = command(store, 'add', synthetic_file)['sha256']
    evidence = Path(next(e['path'] for e in synthetic['evaluations'] if e['role'] == 'validation'))
    evidence_value = json.loads(evidence.read_bytes())
    verdict = approve(synthetic, synthetic_hash)
    disclosed = qualified(dict(synthetic, rule_id='synthetic-disclosed', family='synthetic-disclosed'), 'disclosed_disjoint')
    disclosed_file = save(out / 'DisclosedCandidate.json', disclosed)
    disclosed_hash = command(store, 'add', disclosed_file)['sha256']
    disclosed_verdict = approve(disclosed, disclosed_hash, 'disclosed_disjoint')
    understated = dict(disclosed_verdict, evidence_level='blind')
    command(store, 'apply', save(out / 'UnderstatedVerdict.json', understated), expected=1, contains='blind verdict conflicts with disclosed validation')
    approved(disclosed, disclosed_file, 'DisclosedVerdict.json')
    disclosed_conditions = save(out / 'DisclosedConditions.json', disclosed['conditions'])
    command(store, 'lookup', disclosed['family'], disclosed_conditions, expected=1, contains='disclosed-disjoint validation requires explicit acceptance')
    command(store, 'lookup', disclosed['family'], disclosed_conditions, '--evidence-level', 'disclosed_disjoint')
    command(store, 'lookup', disclosed['family'], disclosed_conditions, '--evidence-level', 'disclosed_disjoint', '--purpose', 'write', expected=1, contains='cannot be returned for writing')
    unresolved_store = out / 'UnresolvedSyntheticStore'
    command(unresolved_store, 'add', candidate)
    unresolved_verdict = dict(verdict, rule_id=base['rule_id'], knowledge_sha256=identity, reasons=['SYNTHETIC test only, not validation'])
    command(unresolved_store, 'apply', save(out / 'UnresolvedSYNTHETICVerdict.json', unresolved_verdict), expected=1, contains='verdict omits candidate evaluation')
    command(unresolved_store, 'lookup', base['family'], conditions, expected=1, contains='candidate not validated')
    synthetic_conditions = save(out / 'SyntheticConditions.json', synthetic['conditions'])
    verdict_file = save(out / 'SYNTHETIC-Verdict.json', verdict)
    for name in ('held', 'false-match', 'no-training'):
        forged = qualified(dict(synthetic, rule_id='forged-' + name, family='forged-' + name))
        ref = forged['evaluations'][1]
        value = json.loads(Path(ref['path']).read_bytes())
        if name == 'held':
            value['rows'][0].update(matched=None, reason='no accepted measurement')
        elif name == 'false-match':
            value['rows'][0]['predicted'] = 9
        else:
            forged['evaluations'].pop(0)
        ref['sha256'] = sha(save(Path(ref['path']), value))
        forged_hash = command(store, 'add', save(out / (name + '.json'), forged))['sha256']
        command(store, 'apply', save(out / (name + '-Verdict.json'), approve(forged, forged_hash)), expected=1, contains='gate checks refuse this rule')
        command(store, 'lookup', forged['family'], synthetic_conditions, expected=1, contains='candidate not validated')
        # Stores written before the gate was enforced may already hold such a verdict.
        legacy = (out / (name + '-Verdict.json')).read_bytes()
        with sqlite3.connect(store / 'Knowledge.sqlite3') as db:
            db.execute('INSERT INTO objects VALUES (?, ?)', (hashlib.sha256(legacy).hexdigest(), legacy))
            db.execute('INSERT INTO verdicts VALUES (?, ?, ?)', (hashlib.sha256(legacy).hexdigest(), forged_hash, 'validated'))
        command(store, 'lookup', forged['family'], synthetic_conditions, expected=1, contains='gate checks refuse this rule')
    approved(synthetic, synthetic_file, 'SYNTHETIC-GateVerdict.json')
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
    counterexample = qualified(dict(synthetic, rule_id='synthetic-counterexample', family='synthetic-counterexample', counterexamples=['synthetic contradictory observation']))
    counter_hash = command(store, 'add', save(out / 'Counterexample.json', counterexample))['sha256']
    command(store, 'apply', save(out / 'CounterexampleVerdict.json', approve(counterexample, counter_hash)), expected=1, contains='gate checks refuse this rule')
    command(store, 'lookup', counterexample['family'], synthetic_conditions, expected=1, contains='candidate not validated')
    bad_implementation = qualified(dict(synthetic, rule_id='changed-implementation', family='changed-implementation', implementation=[dict(implementation[0], sha256='0'*64)] + implementation[1:]))
    bad_hash = command(store, 'add', save(out / 'ChangedImplementation.json', bad_implementation))['sha256']
    command(store, 'apply', save(out / 'ChangedImplementationVerdict.json', approve(bad_implementation, bad_hash)), expected=1, contains='gate checks refuse this rule')
    command(store, 'lookup', bad_implementation['family'], synthetic_conditions, expected=1, contains='candidate not validated')
    bad_reader = qualified(dict(synthetic, rule_id='changed-reader', family='changed-reader', reader_files=[dict(reader_pin, sha256='0'*64)]))
    bad_hash = command(store, 'add', save(out / 'ChangedReader.json', bad_reader))['sha256']
    command(store, 'apply', save(out / 'ChangedReaderVerdict.json', approve(bad_reader, bad_hash)), expected=1, contains='gate checks refuse this rule')
    command(store, 'lookup', bad_reader['family'], synthetic_conditions, expected=1, contains='candidate not validated')
    dependent = qualified(dict(synthetic, rule_id='synthetic-dependent', family='synthetic-dependent', dependencies=[{'rule_id': synthetic['rule_id'], 'knowledge_sha256': synthetic_hash}]))
    dep_hash = command(store, 'add', save(out / 'Dependent.json', dependent))['sha256']
    approved(dependent, out / 'Dependent.json', 'DependentVerdict.json')
    leaf = qualified(dict(synthetic, rule_id='synthetic-leaf', family='synthetic-leaf', dependencies=[{'rule_id': dependent['rule_id'], 'knowledge_sha256': dep_hash}]))
    leaf_hash = command(store, 'add', save(out / 'Leaf.json', leaf))['sha256']
    leaf_gate = approved(leaf, out / 'Leaf.json', 'LeafVerdict.json')
    command(store, 'lookup', leaf['family'], synthetic_conditions)
    incompatible = qualified(dict(dependent, rule_id='incompatible-dependent', family='incompatible-dependent', conditions=dict(synthetic['conditions'], native_class='moFavoriteFolder_c')))
    incompatible_hash = command(store, 'add', save(out / 'Incompatible.json', incompatible))['sha256']
    approved(incompatible, out / 'Incompatible.json', 'IncompatibleVerdict.json')
    incompatible_conditions = save(out / 'IncompatibleConditions.json', incompatible['conditions'])
    with sqlite3.connect(store / 'Knowledge.sqlite3') as db:
        db.execute('DELETE FROM gates WHERE rule_id=?', (leaf['rule_id'],))
    command(store, 'lookup', leaf['family'], synthetic_conditions, expected=1, contains='no recorded gate history')
    command(store, 'apply', out / 'LeafVerdict.json', '--gate-store', leaf_gate)
    command(store, 'lookup', leaf['family'], synthetic_conditions)
    command(store, 'lookup', incompatible['family'], incompatible_conditions, expected=1, contains='dependency condition differs: native_class')
    later = subprocess.run([sys.executable, '-B', str(HERE / 'RuleGate.py'), 'evaluate', '--record', str(out / 'Incompatible.json'),
                            '--store', str(out / 'Gate-incompatible-dependent'), '--baseline', str(save(out / 'BadRanking.json', {})),
                            '--candidate', str(out / 'BadRanking.json')], capture_output=True, text=True)
    assert later.returncode == 3, later.stdout + later.stderr
    command(store, 'apply', out / 'IncompatibleVerdict.json', '--gate-store', out / 'Gate-incompatible-dependent', expected=1, contains='not the latest gate result')
    command(store, 'lookup', incompatible['family'], incompatible_conditions, expected=1, contains='not the latest gate result')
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
    # A new attempt must withdraw the earlier success before it runs, not only once its own verdict lands.
    chained = qualified(dict(synthetic, rule_id='synthetic-chain', family='synthetic-chain'))
    record_file = save(out / 'Chain.json', chained)
    chain_store = out / 'ChainStore'
    chain = [sys.executable, '-B', str(HERE / 'RunRuleChain.py'), '--record', str(record_file),
             '--evaluations', str(out / 'Evidence-synthetic-chain'), '--store', str(chain_store)]
    first = subprocess.run(chain, capture_output=True, text=True)
    assert first.returncode == 0, first.stdout + first.stderr
    command(chain_store / 'Knowledge', 'lookup', chained['family'], synthetic_conditions)
    ranking = save(out / 'EmptyRanking.json', {})
    marker = out / 'ChainBarrier'
    process = subprocess.Popen([*chain, '--before', str(ranking), '--after', str(ranking)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                               env=dict(os.environ, RULE_CHAIN_TEST_AFTER_GATE=str(marker)))
    deadline = time.monotonic() + 120
    while not marker.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(.05)
    assert marker.exists(), 'chain did not reach the barrier'
    process.kill(); process.wait(timeout=10)
    command(chain_store / 'Knowledge', 'lookup', chained['family'], synthetic_conditions, expected=1, contains='unfinished evaluation for rule')
    marker.unlink()
    resumed = subprocess.run([*chain, '--before', str(ranking), '--after', str(ranking)], capture_output=True, text=True)
    assert resumed.returncode == 3, resumed.stdout + resumed.stderr
    command(chain_store / 'Knowledge', 'lookup', chained['family'], synthetic_conditions, expected=1, contains='held rule')
    orphaned = qualified(dict(synthetic, rule_id='synthetic-orphan', family='synthetic-orphan'))
    argv = [sys.executable, '-B', str(HERE / 'RunRuleChain.py'), '--record', str(save(out / 'Orphan.json', orphaned)),
            '--evaluations', str(out / 'Evidence-synthetic-orphan'), '--store', str(chain_store)]
    marker = out / 'orphan-gate'
    process = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, RULE_GATE_TEST_BEFORE_PUBLISH=str(marker)))
    deadline = time.monotonic() + 120
    while not marker.exists() and time.monotonic() < deadline:
        time.sleep(.02)
    process.kill(); process.wait()
    assert marker.exists(), 'gate did not reach publication'
    resumed = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(3)
    assert resumed.poll() is None, 'rerun did not wait for the running gate'
    marker.unlink()
    output, error = resumed.communicate(timeout=300)
    assert resumed.returncode == 0 and json.loads(output)['lookup']['status'] == 'validated', output + error
    with sqlite3.connect(chain_store / 'Gate/synthetic-orphan/GateHistory.sqlite3') as db:
        assert len(json.loads(db.execute('SELECT state FROM history').fetchone()[0])['versions']) == 1, 'the cohort was evaluated twice'
    print('a gate that outlived its killed chain: its approval was used once', flush=True)
    rival = qualified(dict(synthetic, rule_id='synthetic-rival', family='synthetic-orphan'))
    rival_argv = [*argv[:4], str(save(out / 'Rival.json', rival)), '--evaluations', str(out / 'Evidence-synthetic-rival'), '--store', str(chain_store)]
    damaged = json.loads((out / 'Evidence-synthetic-rival/validation.json').read_bytes())
    damaged['rows'][0].update(matched=None, reason='unresolved')
    pinned = pin(save(out / 'Evidence-synthetic-rival/validation.json', damaged), 'validation')
    rival['evaluations'] = [pinned if e['role'] == 'validation' else e for e in rival['evaluations']]
    save(out / 'Rival.json', rival)
    assert subprocess.run(rival_argv, capture_output=True).returncode == 3, 'the rival should be held'
    command(chain_store / 'Knowledge', 'lookup', orphaned['family'], save(out / 'OrphanConditions.json', orphaned['conditions']))
    second = qualified(dict(synthetic, rule_id='synthetic-second', family='synthetic-orphan'))
    second_argv = [*argv[:4], str(save(out / 'Second.json', second)), '--evaluations', str(out / 'Evidence-synthetic-second'), '--store', str(chain_store)]
    assert json.loads(subprocess.run(second_argv, capture_output=True, text=True).stdout)['verdict']['verdict'] == 'validated', 'the second rule should pass its gate'
    command(chain_store / 'Knowledge', 'lookup', orphaned['family'], out / 'OrphanConditions.json', expected=1, contains='ambiguous matching rules')
    with sqlite3.connect(chain_store / 'Knowledge/Knowledge.sqlite3') as db:
        db.execute("DELETE FROM verdicts WHERE knowledge_hash IN (SELECT hash FROM candidates WHERE rule_id='synthetic-second')")
        db.execute("DELETE FROM candidates WHERE rule_id='synthetic-second'")
    print('a held rival does not block its successor; two approved rivals do', flush=True)
    from GapKnowledge import Store
    watched, writer = Store(chain_store / 'Knowledge'), []
    verify = watched.verify
    def interleaved(*values, **options):
        with sqlite3.connect(chain_store / 'Knowledge/Knowledge.sqlite3', timeout=.2) as other:
            try:
                other.execute("INSERT INTO pending VALUES ('synthetic-orphan', 'during-lookup')")
                other.commit()
            except sqlite3.OperationalError as problem:
                writer.append(str(problem))
                other.rollback()
        return verify(*values, **options)
    watched.verify = interleaved
    watched.lookup(orphaned['family'], orphaned['conditions'])
    watched.db.close()
    assert writer == ['database is locked'], 'a withdrawal slipped into a lookup: ' + str(writer)
    print('a withdrawal cannot slip into a lookup', flush=True)
    print('SIGKILL between gate and apply: earlier success withdrawn; resume stored the held verdict', flush=True)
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
