# SPDX-License-Identifier: MIT
"""Exercise the promotion gate as separate processes with retained training and damaged copies."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
GATE = HERE / 'RuleGate.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def load(path):
    return json.loads(path.read_text())



def gate_history(store):
    with sqlite3.connect(store / 'GateHistory.sqlite3') as db:
        row = db.execute('SELECT state FROM history WHERE id=1').fetchone()
    return json.loads(row[0])

def execute(*args, env=None):
    return subprocess.run([sys.executable, '-B', str(GATE), *map(str, args)], capture_output=True, text=True, env=env)


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def build(folder, template):
    folder.mkdir()
    record = copy.deepcopy(load(template / 'Knowledge.json'))
    record['conditions'] = {'container_version': 4, 'generation': 19000, 'native_class': 'moExtrusion_c', 'schema': [64, 192]}
    train = copy.deepcopy(load(template / 'Training.json'))
    val = copy.deepcopy(train)
    val['role'], val['lineage'] = 'validation', 'independent-validation'
    val['validation_evidence'] = 'blind'
    remap = {}
    evidence = []
    evidence_paths = {}
    for i, item in enumerate(train['evidence']):
        original = Path(item['path'])
        if item['sha256'] in train['roster'] or item['sha256'] == train['rows'][0]['measurement_sha256']:
            dest = folder / ('independent-' + str(i))
            dest.write_bytes(original.read_bytes() + b'\nvalidation-fixture')
            remap[item['sha256']] = sha(dest)
            evidence.append(dict(path=str(dest), sha256=sha(dest)))
            evidence_paths[item['sha256']] = str(dest)
    val['evidence'] = evidence
    val['roster'] = [remap[x] for x in train['roster']]
    for row in val['rows']:
        row['source_path'] = evidence_paths[row['source_sha256']]
        row['source_sha256'] = remap[row['source_sha256']]
        row['measurement_path'] = evidence_paths[row['measurement_sha256']]
        row['measurement_sha256'] = remap[row['measurement_sha256']]
    neg = copy.deepcopy(val)
    neg['role'], neg['lineage'] = 'negative', val['lineage']
    neg.pop('validation_evidence')
    neg['rows'] = [neg['rows'][0]]
    neg['rows'][0]['matched'], neg['rows'][0]['predicted'] = True, 'deliberately wrong'
    neg['roster'] = [neg['rows'][0]['source_sha256']]
    record['evaluations'] = []
    for name, ev in [('training', train), ('validation', val), ('negative', neg)]:
        path = folder / (name + '.json')
        save(path, ev)
        record['evaluations'].append(dict(path=str(path.resolve()), sha256=sha(path), role=name))
    source, field = val['rows'][0]['source_sha256'], val['rows'][0]['field']
    gap = 'a' * 16
    part = dict(paths=['synthetic-original'], design='test', strict=True, roster=['extrusion'], coverage={'features': 1}, gaps=[gap])
    ranking = dict(schema_version=1, reader_revision=record['reader_revision'], rule_sha256='b' * 64,
                   parts={source: part}, unavailable={}, ranked=[dict(gap=gap, stage='field', reason='unread', owner=None, category='format', field=field)])
    candidate = copy.deepcopy(ranking)
    candidate['parts'][source]['gaps'] = []
    candidate['ranked'] = []
    record['claimed_repairs'] = [dict(source_sha256=source, field=field, gap=gap)]
    save(folder / 'baseline.json', ranking)
    save(folder / 'candidate.json', candidate)
    save(folder / 'record.json', record)


def repin(folder, role):
    record = load(folder / 'record.json')
    for ref in record['evaluations']:
        ref['sha256'] = sha(folder / ref['path'])
    save(folder / 'record.json', record)


def run(folder, store=None, env=None):
    return execute('evaluate', '--record', folder / 'record.json', '--baseline', folder / 'baseline.json',
                   '--candidate', folder / 'candidate.json', '--store', store or folder / 'store', env=env)


def mutation(folder, case):
    record = load(folder / 'record.json')
    train, val, neg = [load(folder / (r + '.json')) for r in ('training', 'validation', 'negative')]
    baseline, candidate = load(folder / 'baseline.json'), load(folder / 'candidate.json')
    if case == 'missing evaluation':
        record['evaluations'] = [r for r in record['evaluations'] if r['role'] != 'validation']
    elif case == 'empty roster':
        val['roster'] = []
    elif case == 'row missing':
        val['rows'] = [r for r in val['rows'] if r['source_sha256'] != val['roster'][0]]
    elif case == 'dropped field':
        val['rows'].pop()
    elif case == 'changed implementation':
        record['implementation'][0]['sha256'] = '0' * 64
    elif case == 'changed evaluation':
        (folder / 'training.json').write_text('{}')
        return
    elif case == 'changed evidence':
        Path(val['evidence'][0]['path']).write_bytes(b'changed')
    elif case == 'source overlap':
        val['roster'][0] = train['roster'][0]
        for row in val['rows']:
            if row['source_sha256'] not in val['roster']:
                row['source_sha256'] = train['roster'][0]
    elif case == 'lineage overlap':
        val['lineage'] = train['lineage']
    elif case == 'missing negative':
        record['evaluations'] = [r for r in record['evaluations'] if r['role'] != 'negative']
    elif case == 'negative survived':
        neg['rows'][0]['matched'], neg['rows'][0]['predicted'] = False, neg['rows'][0]['measured']
    elif case == 'held row':
        val['rows'][0]['matched'] = None
        val['rows'][0]['reason'] = 'unresolved'
    elif case == 'unrelated repair':
        record['claimed_repairs'][0]['field'] = 'unrelated'
    elif case == 'reader revision':
        val['reader_revision'] = '0' * 40
    elif case == 'ranking roster':
        candidate['parts']['c' * 64] = candidate['parts'].pop(next(iter(candidate['parts'])))
    elif case == 'ranking dropped control':
        candidate['parts'][next(iter(candidate['parts']))]['roster'] = []
    elif case == 'contradiction':
        val['rows'][-1]['matched'], val['rows'][-1]['predicted'] = False, 'deliberately wrong'
    elif case == 'false match':
        val['rows'][-1]['predicted'] = 'deliberately wrong'
    elif case == 'metre tolerance':
        for item in record['fields']:
            item['unit'] = 'm'
        row = next(r for r in val['rows'] if type(r['measured']) is float)
        row['predicted'] = row['measured'] + 5e-7
    elif case == 'nested metre tolerance':
        for item in record['fields']:
            item['unit'] = 'm'
        row = next(r for r in val['rows'] if type(r['measured']) is float)
        row['measured'], row['predicted'] = {'value': [0.0]}, {'value': [5e-7]}
    elif case == 'curve metre tolerance':
        old, curve = record['fields'][0]['name'], [{'start_m': [0.0, 0.0, 0.0], 'end_m': [1.0, 0.0, 0.0]}]
        record['fields'][0].update(name='world_curves', unit='mm')
        for evidence in (train, val, neg):
            for row in evidence['rows']:
                if row['field'] == old:
                    row.update(field='world_curves', predicted=curve, measured=curve)
        for item in [record['claimed_repairs'][0], *baseline['ranked']]:
            if item['field'] == old:
                item['field'] = 'world_curves'
        next(r for r in val['rows'] if r['field'] == 'world_curves')['predicted'] = [{'start_m': [5e-7, 0.0, 0.0], 'end_m': [1.0, 0.0, 0.0]}]
    elif case == 'generation not shown':
        record['conditions']['generation'] = 19001
    elif case == 'class not shown':
        record['conditions']['native_class'] = 'moCut_c'
    elif case == 'number out of range':
        next(r for r in val['rows'] if type(r['measured']) is float)['predicted'] = 10 ** 400
    elif case == 'nested too deep':
        deep = 1
        for _ in range(650):
            deep = [deep]
        val['rows'][-1]['predicted'] = val['rows'][-1]['measured'] = deep
    elif case in ('constant validation', 'constant evidence'):
        # Every value is right, but one answer copied from training would be right as well.
        fixed = {}
        for row in train['rows']:
            fixed.setdefault(row['field'], row['measured'])
        for ev in (val, train) if case == 'constant evidence' else (val,):
            for row in ev['rows']:
                row['predicted'] = row['measured'] = fixed[row['field']]
    elif case == 'evaluation is null':
        val = None
    elif case == 'unresolved list':
        record['conditions']['schema'] = ['unresolved']
    elif case == 'empty values':
        val['rows'][-1]['predicted'] = val['rows'][-1]['measured'] = None
    elif case == 'negative agrees':
        neg['rows'][0]['predicted'] = neg['rows'][0]['measured']
    elif case == 'regression reuse':
        reuse = copy.deepcopy(val)
        reuse['role'], reuse['lineage'] = 'regression', 'already-disclosed'
        reuse.pop('validation_evidence')
        save(folder / 'regression.json', reuse)
        record['evaluations'].append(dict(path=str((folder / 'regression.json').resolve()), sha256='', role='regression'))
    elif case == 'negative reuse':
        neg['lineage'] = 'already-disclosed'
    elif case == 'write rule':
        record['write_rule'] = True
    elif case == 'ranking revision':
        candidate['reader_revision'] = '0' * 40
    elif case == 'missing source evidence':
        val['evidence'] = []
        val['rows'][0]['source_path'] = None
    else:
        raise AssertionError(case)
    for name, obj in [('record', record), ('training', train), ('validation', val), ('negative', neg), ('baseline', baseline), ('candidate', candidate)]:
        save(folder / (name + '.json'), obj)
    repin(folder, None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reader-root', type=Path, default=Path('/tmp/reader753'))
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    templates = []
    for recipe in ('P03', 'P04'):
        template = out / recipe
        result = execute('convert-retained', '--report', ROOT / 're/automation/Acceptance/RetainedExtrusion' / (recipe + '.json'), '--output', template, '--reader-root', args.reader_root)
        require(result.returncode == 0, 'converter: ' + result.stderr)
        require(load(template / 'Training.json')['role'] == 'training', 'converter incorrectly created validation')
        templates.append(template)
        initial = out / (recipe + '-training-only')
        build(initial, template)
        record = load(initial / 'record.json')
        record['evaluations'] = record['evaluations'][:1]
        record.pop('claimed_repairs')
        save(initial / 'record.json', record)
        actual = run(initial)
        require(actual.returncode == 3 and gate_history(initial / 'store')['versions'][-1]['status'] == 'held', 'training-only must hold')
        print(recipe + ': retained training held')
    cases = ['missing evaluation', 'empty roster', 'row missing', 'dropped field', 'changed implementation', 'changed evaluation',
             'changed evidence', 'source overlap', 'lineage overlap', 'missing negative', 'negative survived', 'held row',
             'unrelated repair', 'reader revision', 'ranking roster', 'ranking dropped control', 'write rule', 'ranking revision',
             'missing source evidence', 'contradiction', 'false match', 'metre tolerance', 'nested metre tolerance', 'unresolved list', 'empty values', 'negative agrees', 'regression reuse', 'negative reuse',
             'curve metre tolerance', 'generation not shown', 'class not shown',
             'number out of range', 'evaluation is null', 'nested too deep', 'constant validation', 'constant evidence']
    valid = out / 'valid'
    build(valid, templates[0])
    actual = run(valid)
    require(actual.returncode == 0, 'valid fixture: ' + actual.stdout + actual.stderr)
    current = gate_history(valid / 'store')['versions'][-1]
    require(len(current['credited_repairs']) == 1 and current['acceptance'] == dict(field='validated', feature='not_established', recipe='not_established', document='not_established', product='not_established'), 'acceptance levels or repair credit wrong')
    require(current['exchange']['knowledge_sha256'] == sha(valid / 'record.json') and current['exchange']['evidence_level'] == 'blind', 'exchange verdict does not pin exact candidate bytes or evidence level')
    print('complete copied fixture: validated field only, exact-byte exchange verdict')
    disclosed = out / 'disclosed'
    build(disclosed, templates[0])
    val = load(disclosed / 'validation.json'); val['validation_evidence'] = 'disclosed_disjoint'; save(disclosed / 'validation.json', val); repin(disclosed, 'validation')
    require(run(disclosed).returncode == 0, 'disclosed-disjoint fixture did not validate')
    require(gate_history(disclosed / 'store')['versions'][-1]['exchange']['evidence_level'] == 'disclosed_disjoint', 'disclosed evidence was mislabeled')
    print('disclosed-disjoint evidence: explicitly labeled')
    expected_reasons = ['missing validation evaluation', 'empty or invalid roster', 'roster source without a row', 'dropped field control',
                        'implementation:', 'changed evidence or implementation hash', 'evidence:', 'training and validation source overlap',
                        'training and validation lineage overlap', 'missing negative evaluation', 'negative hypothesis was not rejected',
                        'held row', 'claimed repair', 'mismatched reader revision', 'same nonempty source roster',
                        'ranking comparison refused', 'write_rule must be false', 'ranking reader revision mismatch',
                        'missing source or measurement evidence file', 'measured contradiction',
                        'validation: reported outcome disagrees', 'validation: reported outcome disagrees',
                        'validation: reported outcome disagrees', 'unresolved knowledge condition',
                        'validation: outcome claimed without a value', 'negative: reported outcome disagrees',
                        'regression and validation source overlap', 'negative and validation source overlap',
                        'validation: reported outcome disagrees', 'conditions are not shown by', 'no record has class', 'validation: invalid row', 'evaluation must be an object', 'recursion',
                        'the field varies elsewhere', 'training already shows every measured value']
    for index, case in enumerate(cases):
        folder = out / ('case-%02d' % index)
        build(folder, templates[0])
        mutation(folder, case)
        actual = run(folder)
        expected = 2 if case == 'contradiction' else 3
        require(actual.returncode == expected, case + ': ' + actual.stdout + actual.stderr)
        current = gate_history(folder / 'store')['versions'][-1]
        require(expected_reasons[index] in ' '.join(current['reasons']) and current['write_rule'] is False, case + ': missing specific reason or write guard: ' + str(current['reasons']))
        print(case + ': ' + current['status'])
    # Failed validation lineages remain retired even when another rule version is supplied.
    history = out / 'history'
    build(history, templates[0])
    mutation(history, 'held row')
    require(run(history).returncode == 3, 'initial held attempt')
    val = load(history / 'validation.json')
    val['rows'][0]['matched'], val['rows'][0]['reason'] = True, None
    save(history / 'validation.json', val)
    changed_impl = [dict(path=str(GATE.relative_to(ROOT)), sha256=sha(GATE))]
    record = load(history / 'record.json')
    record['implementation'] = changed_impl
    save(history / 'record.json', record)
    for role in ('training', 'validation', 'negative'):
        evidence = load(history / (role + '.json'))
        evidence['implementation'], evidence['rule_sha256'] = changed_impl, sha(GATE)
        save(history / (role + '.json'), evidence)
    repin(history, 'validation')
    again = run(history)
    state = gate_history(history / 'store')
    require(again.returncode == 3 and 'validation lineage retired' in ' '.join(state['versions'][-1]['reasons']), 'retired lineage reused')
    print('failed validation lineage in a changed rule version: retired')
    for role in ('validation', 'negative'):
        evidence = load(history / (role + '.json'))
        evidence['lineage'] = 'renamed-campaign'
        save(history / (role + '.json'), evidence)
    repin(history, 'validation')
    require(run(history).returncode == 3, 'renamed failed cohort reused')
    require('validation source already used by an earlier version' in ' '.join(gate_history(history / 'store')['versions'][-1]['reasons']), 'renamed cohort lacks its reason')
    print('failed validation sources under a new campaign name: retired')
    # A new attempt replaces the old visible success before any evidence is examined.
    marker = out / 'before-publish'
    env = os.environ.copy()
    env['RULE_GATE_TEST_BEFORE_PUBLISH'] = str(marker)
    command = [sys.executable, '-B', str(GATE), 'evaluate', '--record', str(valid / 'record.json'), '--baseline', str(valid / 'baseline.json'), '--candidate', str(valid / 'candidate.json'), '--store', str(valid / 'store')]
    child = subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(6000):
            if marker.exists() or child.poll() is not None:
                break
            time.sleep(.02)
        require(marker.exists(), 'did not reach publication barrier')
        state = gate_history(valid / 'store')
        require(state['versions'][0]['status'] == 'validated' and state['versions'][-1]['status'] == 'held', 'stale success visible during attempt')
        child.kill()
        child.wait(timeout=10)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
    state = gate_history(valid / 'store')
    require(state['versions'][-1]['status'] == 'held', 'SIGKILL left success current')
    require(run(valid).returncode == 3, 'interrupted validation lineage reused')
    print('SIGKILL before publication: held; interrupted lineage retired')
    # The killed attempt read these training sources, so they cannot return as validation under new names.
    train, val, neg = [load(valid / (r + '.json')) for r in ('training', 'validation', 'negative')]
    versions = [v for v in state['versions'] if v['reasons'] == ['evaluation interrupted or not completed']]
    require(versions and set(train['roster']) <= set(versions[-1]['disclosed_sources']), 'interrupted attempt lost its disclosed sources')
    print('SIGKILL before publication: training sources stay disclosed')
    # A rule renamed after its cohort failed is still the same family on the same cohort.
    renamed = out / 'renamed'
    build(renamed, templates[0])
    record = load(renamed / 'record.json'); record['rule_id'] = 'renamed-rule'; save(renamed / 'record.json', record)
    for role in ('training', 'validation', 'negative'):
        evidence = load(renamed / (role + '.json')); evidence['rule_id'] = 'renamed-rule'; save(renamed / (role + '.json'), evidence)
    repin(renamed, 'validation')
    gates = out / 'gates'
    failed = out / 'failed'
    build(failed, templates[0])
    mutation(failed, 'held row')
    require(run(failed, gates / 'first').returncode == 3, 'first rule did not fail')
    arguments = ('evaluate', '--record', renamed / 'record.json', '--baseline', renamed / 'baseline.json', '--candidate', renamed / 'candidate.json')
    require(execute(*arguments, '--store', gates / 'alone').returncode == 0, 'renamed fixture is not valid by itself')
    require(execute(*arguments, '--store', gates / 'second', '--related', gates).returncode == 3, 'renamed rule reused a failed cohort')
    require('already failed for another rule' in ' '.join(gate_history(gates / 'second')['versions'][-1]['reasons']), 'renamed rule lacks its reason')
    print('failed cohort under a new rule name: held')
    race = out / 'race'
    build(race, templates[0])
    marker = out / 'mutation-barrier'
    env['RULE_GATE_TEST_BEFORE_PUBLISH'] = str(marker)
    command = [sys.executable, '-B', str(GATE), 'evaluate', '--record', str(race / 'record.json'), '--baseline', str(race / 'baseline.json'), '--candidate', str(race / 'candidate.json'), '--store', str(race / 'store')]
    child = subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(6000):
            if marker.exists() or child.poll() is not None:
                break
            time.sleep(.02)
        require(marker.exists(), 'did not reach mutation barrier')
        (race / 'candidate.json').write_text('{}')
        marker.unlink()
        require(child.wait(timeout=120) == 3, 'changed publication input was not held')
        state = gate_history(race / 'store')
        require('input changed before publication' in ' '.join(state['versions'][-1]['reasons']), 'missing publication race reason')
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()
    print('input changed after evaluation: held at publication')
    print('all process checks passed')


if __name__ == '__main__':
    main()
