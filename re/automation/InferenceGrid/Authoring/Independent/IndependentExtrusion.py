# SPDX-License-Identifier: MIT
"""Evaluate the frozen retained extrusion prediction against disclosed native campaigns."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import RetainedExtrusion as frozen

ROOT = Path(__file__).resolve().parents[5]
RULE = Path(__file__).with_name('RetainedExtrusion.py')
RULE_HASH = '4cc069e5eee118ca113f0cde7507e24e690513e257a84f7547f33ab245d063fd'
REVISION = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'
CAMPAIGNS = {
    'feature-ladder-recovery': ('re/solidworks/FeatureLadderRecovery', 'd9df29c43e811c1e4d1e7b5071a84a110d1ed5afa06921135396f851f82a1c84'),
    'feature-ladders-2026': ('re/FeatureLadders2026', '4c3e830c1d42813607a8b68c77cbc71f35d86fadd524b5345db926cf2b81bb7f'),
    'native-placement-2026': ('re/NativePlacement2026', '0d71fa6c532819d54993cd4462a55195e13371b402ab423c1f7da012bee355ff'),
}
FIELDS = ('volume_mm3', 'area_mm2', 'center_of_mass_mm')
HYPOTHESES = ('reversed_direction', 'wrong_support_plane', 'depth_ignored')
TRAINING = {'P03':'c80879bda4bfdb5525c438e33c2fa25734f9a08ede1c1498c1ca0de772718e52', 'P04':'8f3553249f2cb6cc0756ee935b185dfd7f1606f2cb881544fbb2a292ecffc1e5'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def artifact(root, index, name):
    check(name in index, 'missing manifest artifact: ' + name)
    raw = (root / name).read_bytes()
    item = index[name]
    check(digest(raw) == item['sha256'] and len(raw) == item['size_bytes'], 'artifact changed: ' + name)
    return raw


def load_manifest(name):
    path, expected = CAMPAIGNS[name]
    root = ROOT / path
    raw = (root / 'Manifest.json').read_bytes()
    check(digest(raw) == expected, 'manifest changed: ' + path)
    manifest = json.loads(raw)
    artifacts = manifest['artifacts']
    index = {a['path']: a for a in artifacts}
    check(len(index) == len(artifacts), 'duplicate manifest artifacts')
    return root, manifest, index


def read_index(reads):
    check(reads.is_dir(), 'finished read output missing')
    indexed = {}
    for path in reads.glob('*/receipt.json'):
        raw = path.read_bytes()
        receipt = json.loads(raw)
        key = receipt['sha256']
        indexed.setdefault(key, []).append((path.parent, receipt, digest(raw)))
    return indexed


def document(source, indexed):
    check(source in indexed, 'missing strict reader result for ' + source)
    check(len(indexed[source]) == 1, 'duplicate strict reads for source ' + source)
    directory, receipt, receipt_hash = indexed[source][0]
    raw = (directory / 'document.json').read_bytes()
    check(receipt['revision'] == REVISION and receipt['strict'] is True and not receipt['errors'] and receipt['document'] == digest(raw), 'invalid strict read for ' + source)
    doc = json.loads(raw)
    check(doc['source']['sha256'] == source, 'neutral source mismatch for ' + source)
    return doc, digest(raw), receipt_hash


def measures(row):
    values = {'volume_mm3': row['volume_m3'] * 1e9, 'area_mm2': row['area_m2'] * 1e6,
              'center_of_mass_mm': [x * 1000 for x in row['centroid_m']]}
    check(len(values['center_of_mass_mm']) == 3 and all(math.isfinite(x) for x in [values['volume_mm3'], values['area_mm2'], *values['center_of_mass_mm']]) and values['volume_mm3'] > 0 and values['area_mm2'] > 0, 'invalid native measurements')
    return values


def prediction(doc, hypothesis, baseline):
    result = frozen.predict(doc, hypothesis, baseline)
    check(len(result['features']) == 1 and result['features'][0]['operation'] == 'create' and result['features'][0]['end_condition'] == 'blind', 'area requires a single blind create box')
    feature = result['features'][0]
    curves = feature['world_curves']
    lengths = [math.dist(*line['ends']) for line in curves]
    check(len(lengths) == 4 and all(x > 0 for x in lengths), 'invalid box profile')
    lengths.sort()
    check(frozen.SameValues(lengths[0], lengths[1]) and frozen.SameValues(lengths[2], lengths[3]), 'nonrectangular box')
    a, b, depth = lengths[0], lengths[2], feature['depth_mm']
    return {'volume_mm3': result['volume_mm3'], 'area_mm2': 2 * (a*b + a*depth + b*depth), 'center_of_mass_mm': result['center_of_mass_mm']}


def one_row(source, measurement, field, predicted, measured, matched, reason=None):
    return dict(source_sha256=source, measurement_sha256=measurement, field=field,
                predicted=predicted, measured=measured, matched=matched, reason=reason)


def hold(rows, negatives, source, measurement, reason, measured=None):
    rows.append(one_row(source, measurement, 'box_properties', None, measured, None, reason))
    for hypothesis in HYPOTHESES:
        negatives.append(one_row(source, measurement, hypothesis, None, None, None, 'not separated'))


def evaluate(name, reads, training):
    root, manifest, index = load_manifest(name)
    ladder_root, ladder, _ = load_manifest('feature-ladders-2026')
    ladder_cases = {c['case']['id']: c['case'] for c in ladder['cases'] if c['case']['id'].startswith('solidworks-')}
    rows, negatives, provenance, roster = [], [], {}, []
    statuses = Counter()
    source_seen = set()
    for case in manifest['cases']:
        case_id = case['case'] if isinstance(case['case'], str) else case['case']['id']
        if not case_id.startswith('solidworks-'):
            continue
        files = case.get('decodes', []) if name == 'feature-ladders-2026' else case.get('files', [])
        if not files:
            continue
        metadata = ladder_cases[case_id] if name == 'feature-ladder-recovery' else case['case']
        file_map = {Path(f['native_path']).stem: f for f in files}
        check(len(file_map) == len(files) and set(file_map) <= {'control-before', 'control-after', 'variation'}, 'invalid case file inventory')
        qualified = (case.get('capture_status') == 'complete_controlled_batch' if name == 'feature-ladder-recovery' else case.get('status') == 'native_completed' if name == 'feature-ladders-2026' else case.get('native_status') == 'completed' and all(f.get('native_batch_qualified') is True for f in files))
        gt_name = f'Cases/{case_id}/GroundTruth.json'
        gt_hash = None
        observations = {}
        if qualified:
            check(set(file_map) == {'control-before', 'control-after', 'variation'}, 'incomplete qualified batch')
            gt_raw = artifact(root, index, gt_name)
            gt_hash = digest(gt_raw)
            gt = json.loads(gt_raw)
            check(gt['status'] == 'completed' and gt['application'] == 'solidworks', 'invalid ground truth')
            observations = {r['case']: r for r in gt['cases']}
            check(len(observations) == 3 and set(observations) == set(file_map), 'ground truth roster mismatch')
            check(frozen.SameValues(measures(observations['control-before']), measures(observations['control-after'])) and frozen.SameValues(observations['control-before']['parameters_mm'], observations['control-after']['parameters_mm']), 'controls disagree')
        baseline = None
        if qualified and file_map['control-before']['source_sha256'] in reads:
            base = file_map['control-before']
            base_doc, _, _ = document(base['source_sha256'], reads)
            features = [f for f in base_doc['feature_timeline']['$tuple'] if (f.get('definition') or {}).get('$type') == 'ExtrusionFeature' and not f['suppressed']]
            if len(features) == 1 and features[0]['definition'].get('length'):
                baseline = features[0]['definition']['length']['value']
        for label, f in sorted(file_map.items()):
            source, path = f['source_sha256'], f['native_path']
            check(path == f'Cases/{case_id}/{label}.SLDPRT', 'unexpected case path')
            check(digest(artifact(root, index, path)) == source, 'source/manifest mismatch')
            check(source not in source_seen and source not in training, 'source repeated or used for training')
            source_seen.add(source); roster.append(source)
            info = {'path': path, 'case': case_id, 'plane': metadata['plane'], 'reverse': metadata['reverse'], 'split': metadata.get('split', 'discovery'), 'measurement_path': gt_name if qualified else None}
            provenance[source] = info
            if not qualified:
                hold(rows, negatives, source, None, 'excluded: failed native batch, no healthy after-control or ground truth')
                statuses['excluded'] += 1
                continue
            obs = observations[label]
            check(obs['sha256'] == source, 'ground truth source hash mismatch')
            if source not in reads:
                hold(rows, negatives, source, gt_hash, 'held: no finished strict reader result')
                statuses['held'] += 1
                continue
            doc, neutral_hash, receipt_hash = document(source, reads)
            info.update(neutral_sha256=neutral_hash, reader_receipt_sha256=receipt_hash)
            measured = measures(obs)
            try:
                pred = prediction(doc, 'reader', baseline)
            except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError) as exc:
                rows.append(one_row(source, gt_hash, 'box_properties', None, measured, None, 'prediction held: ' + str(exc)))
                for hypothesis in HYPOTHESES:
                    try:
                        if hypothesis == 'depth_ignored':
                            check(baseline is not None, 'no decoded baseline depth')
                        alternative = prediction(doc, hypothesis, baseline)
                        negatives.append(one_row(source, gt_hash, hypothesis, alternative, measured, None, 'not separated: frozen prediction held'))
                    except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError):
                        negatives.append(one_row(source, gt_hash, hypothesis, None, None, None, 'not separated'))
                statuses['held'] += 1
                continue
            matched = frozen.SameValues(pred, measured)
            rows.append(one_row(source, gt_hash, 'box_properties', pred, measured, matched))
            statuses['matched' if matched else 'counterexample'] += 1
            for hypothesis in HYPOTHESES:
                try:
                    if hypothesis == 'depth_ignored':
                        check(baseline is not None, 'no decoded baseline depth')
                    alternative = prediction(doc, hypothesis, baseline)
                    different = [k for k in FIELDS if not frozen.SameValues(pred[k], alternative[k])]
                    if not different:
                        negatives.append(one_row(source, gt_hash, hypothesis, None, None, None, 'not separated: alternative and frozen prediction coincide'))
                        continue
                    mismatches = [k for k in different if not frozen.SameValues(alternative[k], measured[k])]
                    field = (mismatches or different)[0]
                    result = bool(mismatches)
                    reason = 'alternative differs from native measurement' if result else 'alternative agrees with native measurement'
                    negatives.append(one_row(source, gt_hash, hypothesis + '.' + field, alternative[field], measured[field], result, reason))
                except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError) as exc:
                    negatives.append(one_row(source, gt_hash, hypothesis, None, measured, None, 'not separated: ' + str(exc)))
    expected_case_paths = {info['path'] for info in provenance.values()}
    disk_case_paths = {str(p.relative_to(root)) for p in (root / 'Cases').glob('solidworks-*/*.SLDPRT')}
    check(expected_case_paths == disk_case_paths, 'manifest and on-disk case files differ')
    if name == 'feature-ladder-recovery':
        salvage = json.loads(artifact(root, index, 'FailedBatchSalvage.json'))
        for item in salvage:
            if item['outcome'] != 'strict_decoded':
                continue
            path = 'FailedAttempt/solidworks-068/' + Path(item['source']).name
            source = digest(artifact(root, index, path))
            check(source == item['source_sha256'] and source not in source_seen and source not in training, 'salvage source mismatch')
            roster.append(source); source_seen.add(source)
            provenance[source] = {'path': path, 'case': 'failed solidworks-068', 'measurement_path': None}
            hold(rows, negatives, source, None, 'excluded: failed native batch, no healthy after-control or ground truth')
            statuses['excluded'] += 1
        expected_salvage = {info['path'] for info in provenance.values() if info['path'].startswith('FailedAttempt/')}
        actual_salvage = {str(p.relative_to(root)) for p in (root / 'FailedAttempt').glob('*/*.SLDPRT')}
        check(expected_salvage == actual_salvage, 'unlisted salvage files')
    for row in rows + negatives:
        info = provenance[row['source_sha256']]
        row['source_path'] = str((root / info['path']).relative_to(ROOT))
        row['measurement_path'] = str((root / info['measurement_path']).relative_to(ROOT)) if info['measurement_path'] else None
    check(roster and {r['source_sha256'] for r in rows} == set(roster) == {r['source_sha256'] for r in negatives}, 'incomplete evaluation roster')
    dependencies = [Path(__file__), ROOT / 're/automation/NativeAcceptance/CompareDocument.py', RULE.with_name('GapRanking.py')]
    dependency_hashes = [{'path': str(p.relative_to(ROOT)), 'sha256': digest(p.read_bytes())} for p in dependencies]
    common = dict(harness_and_dependencies=dependency_hashes, schema_version=1, rule_id='retained-rectangular-extrusion', family='extrusion', rule_sha256=RULE_HASH,
                  implementation=[{'path': str(RULE.relative_to(ROOT)), 'sha256': RULE_HASH}], reader_revision=REVISION,
                  lineage=name, roster=roster, publication=False, native_acceptance='not_established')
    validation = dict(common, role='validation', manifest={'path': f'{root.relative_to(ROOT)}/Manifest.json', 'sha256': CAMPAIGNS[name][1]}, provenance=provenance, summary=dict(statuses), rows=rows)
    if name == 'feature-ladder-recovery':
        validation['case_metadata_manifest'] = {'path': str((ladder_root/'Manifest.json').relative_to(ROOT)), 'sha256': CAMPAIGNS['feature-ladders-2026'][1]}
    return validation, dict(common, role='negative', rows=negatives)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reads', type=Path, required=True, help='finished /tmp/ladder/Output')
    parser.add_argument('--output', type=Path, required=True, help='new output directory')
    args = parser.parse_args()
    check(digest(RULE.read_bytes()) == RULE_HASH, 'frozen rule hash changed')
    check(not args.output.exists(), 'output must not exist')
    training = set()
    for p, expected in TRAINING.items():
        raw = (ROOT / 're/automation/Acceptance/RetainedExtrusion' / (p + '.json')).read_bytes()
        check(digest(raw) == expected, 'training evidence changed')
        data = json.loads(raw)
        check(data['rule_sha256'] == RULE_HASH, 'training rule hash differs')
        training.update(r['source_sha256'] for r in data['controls'])
    reads = read_index(args.reads)
    reports = {}
    validation_sources = set()
    for name in CAMPAIGNS:
        validation, negative = evaluate(name, reads, training)
        check(not validation_sources.intersection(validation['roster']), 'source repeated between validation campaigns')
        validation_sources.update(validation['roster'])
        reports[name] = (validation, negative)
    check(digest(RULE.read_bytes()) == RULE_HASH, 'frozen rule changed during evaluation')
    args.output.mkdir(parents=True)
    evaluations = []
    counterexamples = []
    for name, (validation, negative) in reports.items():
        for row in validation['rows']:
            if row['matched'] is False:
                counterexamples.append({'source_sha256': row['source_sha256'], 'lineage': name, 'fields': [k for k in FIELDS if not frozen.SameValues(row['predicted'][k], row['measured'][k])]})
        for role, report in (('validation', validation), ('negative', negative)):
            with (args.output / f'{name}-{role}.json').open('x') as stream:
                json.dump(report, stream, separators=(',', ':'), allow_nan=False, sort_keys=True)
                stream.write('\n')
            path = args.output / f'{name}-{role}.json'
            evaluations.append({'path': str(path.resolve().relative_to(ROOT)) if path.resolve().is_relative_to(ROOT) else path.name, 'sha256': digest(path.read_bytes()), 'role': role})
        print(name, validation['summary'], 'sources', len(validation['roster']))
    totals = Counter()
    for validation, _ in reports.values():
        totals.update(validation['summary'])
    knowledge = dict(schema_version=1, rule_id='retained-rectangular-extrusion', family='extrusion',
                     statement='Frozen single rectangular blind-create box prediction against source-bound native mass measurements',
                     status='contradicted' if counterexamples else 'candidate', fields=[{'name': k, 'type': 'vector3' if k == 'center_of_mass_mm' else 'number', 'unit': {'volume_mm3':'mm3', 'area_mm2':'mm2', 'center_of_mass_mm':'mm'}[k], 'encoding': 'derived'} for k in FIELDS],
                     conditions={'shape':'axis-aligned rectangular blind boss', 'source':'strict neutral documents', 'reader_revision':REVISION},
                     implementation=[{'path':str(RULE.relative_to(ROOT)), 'sha256':RULE_HASH}], reader_revision=REVISION, evaluations=evaluations, counterexamples=counterexamples,
                     uncertainty=[f"Validation outcomes: {totals['matched']} matched, {totals['counterexample']} numerical counterexamples, {totals['held']} held, {totals['excluded']} excluded.", 'Same rectangular shape family and related authoring programs, previously disclosed in other research; no independent authoring style or blind unseen shape claim.', 'Ground truth is authoring-time native mass, not target conversion or fresh edit/rebuild/reopen acceptance.', 'Strict decoding and predicted mass do not establish complete feature semantics, generalization or production readiness.'], write_rule=False)
    with (args.output / 'Knowledge.json').open('x') as stream:
        json.dump(knowledge, stream, separators=(',', ':'), allow_nan=False, sort_keys=True)
        stream.write('\n')


if __name__ == '__main__':
    main()
