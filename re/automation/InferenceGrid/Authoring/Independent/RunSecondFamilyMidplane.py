# SPDX-License-Identifier: MIT
"""Run the disclosed, source-pinned midplane experiment without SOLIDWORKS."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import tarfile
import sys

ROOT = Path(__file__).resolve().parents[5]
INDEPENDENT = ROOT / 're/automation/InferenceGrid/Authoring/Independent'
READER_REV = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'
FREEZE = 'b8d4ef5592cf40c41f3843efed57af61b301f422'
RULE = 're/automation/InferenceGrid/Authoring/Independent/SecondFamilyMidplane.py'
RULE_HASH = '8090343a5f969c9d7f8405d3a3e38b9fe74befbb4760ec8c7a63d0170fea9b49'
HELPERS = {'BossMidplaneDepth.py': '492d26a3216131b4295cb58dc75eda9ecc6910972c3f3af68e1f9f1b76ce0e1d',
           'BossTwoDirectionDepth.py': '0fe313a7bbdd53ca857687e058bed79bf9618c08553bcf6cd1395327af96f495',
           'BossDirectionState.py': 'a26c27b099fd44d0fcf68b713d39dd2887a5f6b6ff09cdcdf5e07920327c5844'}
FIXTURES = ROOT / 're/solidworks/CatalogueEndModes/Fixtures'
EVIDENCE_HASH = '69c68182343e6f61ec2953ad75ab4a132a64206ddc256c7fcd15d59cbdc13ff4'
P03 = ROOT / 're/automation/PairedCaptures/P03/solidworks-db1390476325'
P03_HASH = '7d39e0e206340b1c699969064cb343f9ec3b66bd530b98e1bb6498367f6aba85'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def checked(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f'hash changed: {path.name}')
    return data


def write(path, data):
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, indent=2, sort_keys=True, allow_nan=False)
        f.write('\n')


def named(path):
    """Committed evidence stays repository relative; a worker's output elsewhere keeps its absolute path."""
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def loaded_implementation():
    """Pin every repository module the frozen rule loaded, so a helper change invalidates the evidence."""
    base = ROOT / 're/automation'
    paths = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, '__file__', None)}
    names = sorted(p.relative_to(ROOT).as_posix() for p in paths
                   if p.is_relative_to(base) and p != Path(__file__).resolve())
    return [dict(path=name, sha256=digest((ROOT / name).read_bytes())) for name in names]


def harness(implementation):
    """Pin the producer and every other repository module loaded by the time evidence is written."""
    known = {item['path'] for item in implementation}
    runner = Path(__file__).resolve()
    return ([dict(path=runner.relative_to(ROOT).as_posix(), sha256=digest(runner.read_bytes()))]
            + [item for item in loaded_implementation() if item['path'] not in known])


def supplemental(output, observe, archive_type, implementation, rule_hash):
    from EditDifferentials import NumericMatches
    if not output.is_relative_to(ROOT) or not (output / 'Validation.json').is_file():
        raise ValueError('existing completed experiment required')
    knowledge_path = output / 'Knowledge.json'
    knowledge = json.loads(knowledge_path.read_bytes())
    validation = (output / 'Validation.json').read_bytes()
    references = [r for r in knowledge['evaluations'] if r['role'] == 'validation']
    if len(references) != 1 or references[0]['sha256'] != digest(validation):
        raise ValueError('validation is not bound to knowledge record')
    if json.loads(validation)['rule_sha256'] != rule_hash:
        raise ValueError('validation rule differs')
    source = ROOT / 're/automation/Acceptance/CatalogueResident20261203/WorkflowEvidence.tar.xz'
    tar_hash = '288ece2ced0bd6a2ba25925e1f9855ebd0a0289de3b55b0d4f968bd08ff5809d'
    checked(source, tar_hash)
    prefix = 'FreshFull/NativeAttempts/18ede19031c0593c-4353a57d/Capture/Case21f4a83016045dc1/extrude-midplane/'
    names = ['baseline-a', 'baseline-b', 'units-inch', 'edit-width_mm-42', 'edit-depth_mm-16']
    files = ['extrude-midplane-solidworks-' + name + '.SLDPRT' for name in names]
    with tarfile.open(source, 'r:xz') as tar:
        def read(name):
            member = tar.getmember(prefix + name)
            if not member.isfile() or member.size > 1000000:
                raise ValueError('unsupported tar member')
            return tar.extractfile(member).read()
        mraw = read('measurements.json')
        receipt = json.loads(read('receipt.json'))
        if digest(mraw) != '5208f5f7575808e6e7b66849599b2229dca2a19f5f86f4dbdca20536df6394f9' or receipt['measurement_receipt_sha256'] != digest(mraw):
            raise ValueError('supplement measurement differs')
        measurement = json.loads(mraw)
        pins = {r['file']: r for r in receipt['native_files']}
        rows, roster, observations, records = [], [], {}, []
        for name in files:
            raw = read(name)
            if digest(raw) != pins[name]['sha256'] or len(raw) != pins[name]['size_bytes']:
                raise ValueError('supplement source differs from receipt')
            reading = measurement['observations']['reopened_files'][name]
            native, = [f['operation'] for f in reading['feature_tree'] if f.get('operation')]
            if reading['open_status'] != {'errors': 0, 'warnings': 0}:
                raise ValueError('supplement native reopen unhealthy')
            result = observe(raw)
            source_hash = digest(raw)
            roster.append(source_hash)
            for field, predicted, measured in [('end_condition', result['end_condition'], native['end1']),
                                                 ('depth_m', result['depth_m'], native['depth1_m'])]:
                rows.append(dict(source_sha256=source_hash, measurement_sha256=digest(mraw), field=field,
                                 source_path='tar:' + str(source.relative_to(ROOT)) + '!' + prefix + name,
                                 measurement_path='tar:' + str(source.relative_to(ROOT)) + '!' + prefix + 'measurements.json',
                                 predicted=predicted, measured=measured,
                                 matched=math.isclose(predicted, measured, rel_tol=1e-10, abs_tol=1e-13), reason=None))
            prov = result['depth_provenance']
            data = archive_type.from_bytes(raw).require(prov['stream'])
            records.append(data[prov['parameter_offset']:prov['parameter_end']])
            observations[name] = dict(depth_m=result['depth_m'], end_condition=result['end_condition'],
                                      depth_provenance=prov, end_provenance=result['end_provenance'],
                                      matching_depth_byte_sequences=data.count(struct.pack('<d', result['depth_m'])))
        series = [('depth_mm', 'metres', names[-1], struct.pack('<d', rows[1]['measured']), struct.pack('<d', rows[-1]['measured']))]
        matches = list(NumericMatches(records, names, series, 0))
        evaluation = dict(schema_version=1, rule_id='source-owned-midplane', family='midplane-extrusion',
                          rule_sha256=rule_hash, implementation=implementation, harness_and_dependencies=harness(implementation),
                          reader_revision=READER_REV, role='regression', lineage='FreshFull/18ede19031c0593c-4353a57d/Case21f4a83016045dc1',
                          rows=rows, roster=roster, publication=False, native_acceptance='not_established')
        write(output / 'SupplementalRegression.json', evaluation)
        write(output / 'SupplementalExperiment.json', dict(tar_sha256=tar_hash, receipt_sha256=digest(read('receipt.json')),
              measurement_sha256=digest(mraw), observations=observations, differential_matches=matches,
              execution_order='after disclosed validation; candidate and validation are unchanged',
              note='owner-relative record comparison; equal numerical copies elsewhere are not ownership proof'))
    knowledge['evaluations'].append(dict(path=named(output / 'SupplementalRegression.json'),
                                         sha256=digest((output / 'SupplementalRegression.json').read_bytes()), role='regression'))
    knowledge['uncertainty'] = ['the additional repeat/edit controls were analyzed after the disclosed validation',
                                'validation was disclosed before this experiment; not blind',
                                'full native report and bundle for validation are not in git',
                                'no native acceptance or write rule']
    knowledge_path.write_text(json.dumps(knowledge, indent=2, sort_keys=True) + '\n')
    print(json.dumps(dict(supplemental_rows=len(rows), all_matched=all(r['matched'] for r in rows), differential_matches=len(matches),
                          validation_repeated=False)))
    if not all(r['matched'] for r in rows):
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reader', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--supplement', action='store_true')
    args = ap.parse_args()
    reader = args.reader.resolve(strict=True)
    if git(reader, 'rev-parse', 'HEAD').decode().strip() != READER_REV or git(reader, 'status', '--porcelain', '--untracked-files=no'):
        raise ValueError('reader revision or working tree changed')
    # Hash pins carry the freeze: patch delivery rewrites commit ids, so the original freeze commit may be absent.
    checked(ROOT / RULE, RULE_HASH)
    for name, h in HELPERS.items():
        checked(INDEPENDENT / name, h)
    for p in [reader / 'src', ROOT / 're/automation', ROOT / 're/automation/InferenceGrid',
              ROOT / 're/automation/InferenceGrid/Authoring', INDEPENDENT]:
        sys.path.insert(0, str(p))
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(reader / 'src'):
        raise ValueError('wrong reader import')
    from SecondFamilyMidplane import observe
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    fixture_data = json.loads(checked(FIXTURES / 'Evidence.json', EVIDENCE_HASH))
    fixtures = {r['fixture']: r for r in fixture_data}
    observe(checked(FIXTURES / 'Baseline.SLDPRT', fixtures['Baseline.SLDPRT']['source_sha256']))
    implementation = loaded_implementation()
    rule_hash = digest(json.dumps(implementation, sort_keys=True, separators=(',', ':')).encode())
    if args.supplement:
        return supplemental(args.output.resolve(), observe, SldprtArchive, implementation, rule_hash)

    native = json.loads(checked(P03 / 'measurements.json', P03_HASH))
    receipt = json.loads(checked(P03 / 'receipt.json', 'f2308ae749f3d739746301873a49e997e2cf494f9d459e954403b66b17e22a94'))
    if receipt['measurement_receipt_sha256'] != P03_HASH:
        raise ValueError('P03 measurement receipt differs')
    saves = {r['file']: r for r in receipt['native_files']}
    if {r['file']: r['sha256'] for r in native['saves']} != {name: r['sha256'] for name, r in saves.items()}:
        raise ValueError('P03 source pins differ from native measurements')
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    common = dict(schema_version=1, rule_id='source-owned-midplane', family='midplane-extrusion',
                  rule_sha256=rule_hash, implementation=implementation, reader_revision=READER_REV,
                  publication=False, native_acceptance='not_established')
    evaluations = []
    def emit(role, lineage, rows, roster):
        if set(roster) != {r['source_sha256'] for r in rows}:
            raise ValueError('incomplete roster')
        record = dict(common, role=role, lineage=lineage, rows=rows, roster=roster, harness_and_dependencies=harness(implementation))
        if role == 'validation':
            record['validation_evidence'] = 'disclosed_disjoint'
        path = args.output / (role.capitalize() + '.json')
        write(path, record)
        evaluations.append(dict(path=named(path), sha256=digest(path.read_bytes()), role=role))
        return record
    def row(source, measured_hash, field, predicted, measured, matched, reason=None):
        source_paths = {f['source_sha256']: str((FIXTURES / name).relative_to(ROOT)) for name, f in fixtures.items()}
        source_paths.update({entry['sha256']: str((P03 / name).relative_to(ROOT)) for name, entry in saves.items()})
        measurements = {EVIDENCE_HASH: str((FIXTURES / 'Evidence.json').relative_to(ROOT)), P03_HASH: str((P03 / 'measurements.json').relative_to(ROOT))}
        return dict(source_sha256=source, measurement_sha256=measured_hash, field=field,
                    source_path=source_paths[source], measurement_path=measurements[measured_hash], predicted=predicted, measured=measured, matched=matched, reason=reason)
    def fixture(name):
        f = fixtures[name]
        raw = checked(FIXTURES / name, f['source_sha256'])
        result = observe(raw)
        checks = []
        for field, actual, expected in [('end_condition', result['end_condition'], f['native_end1']),
                                        ('depth_m', result['depth_m'], f['native_depth_mm'] / 1000)]:
            checks.append(row(f['source_sha256'], EVIDENCE_HASH, field, actual, expected,
                              math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-13)))
        stream = SldprtArchive.from_bytes(raw).require(result['depth_provenance']['stream'])
        copies = stream.count(struct.pack('<d', result['depth_m']))
        return result, checks, copies
    training, observations = [], {}
    for name in ('Baseline.SLDPRT', 'Inches.SLDPRT', 'Inclined.SLDPRT'):
        result, rows, copies = fixture(name)
        training.extend(rows)
        observations[name] = dict(result=result, matching_depth_byte_sequences=copies)
    train_roster = [fixtures[n]['source_sha256'] for n in ('Baseline.SLDPRT', 'Inches.SLDPRT', 'Inclined.SLDPRT')]
    emit('training', fixtures['Baseline.SLDPRT']['report_sha256'], training, train_roster)
    if not all(r['matched'] for r in training):
        raise ValueError('training contradicted candidate; validation not run')

    blind_name = 'P03-solidworks-baseline-a.SLDPRT'
    blind_source = saves[blind_name]['sha256']
    blind_raw = checked(P03 / blind_name, blind_source)
    native_blind = native['observations']['reopened_files'][blind_name]
    ops = [x['operation'] for x in native_blind['feature_tree'] if x.get('operation')]
    if len(ops) != 1 or ops[0]['end_condition'] != 0 or native_blind['open_status'] != {'errors': 0, 'warnings': 0}:
        raise ValueError('blind negative native control is ambiguous')
    try:
        observe(blind_raw)
    except ValueError as exc:
        rejected = str(exc) == 'outside source-owned midplane boss scope'
        reject_reason = str(exc)
    else:
        rejected, reject_reason = False, 'blind control was admitted'
    source = fixtures['Baseline.SLDPRT']['source_sha256']
    base_depth = observations['Baseline.SLDPRT']['result']['depth_m']
    negative = [row(blind_source, P03_HASH, 'reject-blind-as-midplane', 6, ops[0]['end_condition'], rejected, reject_reason),
                row(source, EVIDENCE_HASH, 'reject-half-depth-as-authored', base_depth / 2,
                    fixtures['Baseline.SLDPRT']['native_depth_mm'] / 1000,
                    not math.isclose(base_depth / 2, fixtures['Baseline.SLDPRT']['native_depth_mm'] / 1000,
                                     rel_tol=1e-10, abs_tol=1e-13), 'half-depth disagrees with native total depth')]
    emit('negative', 'P03 and first midplane capture', negative, [blind_source, source])
    if not all(r['matched'] for r in negative):
        raise ValueError('negative controls failed; validation not run')

    regression = []
    for name in (blind_name, 'P03-solidworks-baseline-b.SLDPRT', 'P03-solidworks-edit-depth_mm-12.SLDPRT'):
        source = saves[name]['sha256']
        raw = checked(P03 / name, source)
        reading = native['observations']['reopened_files'][name]
        measured, = [x['operation'] for x in reading['feature_tree'] if x.get('operation')]
        doc = open_document(raw, source_format='solidworks.sldprt', strict=True,
                            include_brep=False, include_tessellation=False)
        feature, = [x for x in doc.feature_timeline if x.name == 'BlindBoss']
        predicted = feature.definition.length.value / 1000
        ok = (reading['open_status'] == {'errors': 0, 'warnings': 0} and measured['end_condition'] == 0
              and feature.definition.end_condition.value == 'blind'
              and math.isclose(predicted, measured['depth_m'], rel_tol=1e-10, abs_tol=1e-13))
        regression.append(row(source, P03_HASH, 'blind-depth_m', predicted, measured['depth_m'], ok))
    emit('regression', 'P03 paired capture', regression, [r['source_sha256'] for r in regression])
    if not all(r['matched'] for r in regression):
        raise ValueError('regression failed; validation not run')

    original = fixtures['Baseline.SLDPRT']
    replay = observe(checked(FIXTURES / 'Baseline.SLDPRT', original['source_sha256']))
    if replay != observations['Baseline.SLDPRT']['result']:
        raise ValueError('original replay changed')
    result, validation, copies = fixture('HeldDepth.SLDPRT')
    validation_roster = [fixtures['HeldDepth.SLDPRT']['source_sha256']]
    if set(validation_roster) & set(train_roster) or fixtures['HeldDepth.SLDPRT']['report_sha256'] == fixtures['Baseline.SLDPRT']['report_sha256']:
        raise ValueError('validation is not source and lineage disjoint')
    emit('validation', fixtures['HeldDepth.SLDPRT']['report_sha256'], validation, validation_roster)
    observations['HeldDepth.SLDPRT'] = dict(result=result, matching_depth_byte_sequences=copies)
    write(args.output / 'Experiment.json', dict(freeze_commit=FREEZE, helper_sha256=HELPERS,
          observations=observations, replay=dict(source_sha256=original['source_sha256'], identical=True),
          validation_disclosed=True, validation_blind=False, measurement_source='Fixtures/Evidence.json',
          limitations=['initial fixture training lacks repeat and edit archives; supplemental controls were analyzed after validation',
                       'validation values and fixture are previously disclosed',
                       'the validation report and bundle bytes are not in git',
                       'byte copies alone do not identify an authored owner']))
    record = dict(common, statement='For the bounded typed midplane join, moEndSpec_c f0c is the end mode and the owned f818.f18 length parameter f58 is total depth in metres.',
                  status='candidate', fields=[dict(name='end_condition', type='int32', unit='enum', encoding='little-endian'),
                                              dict(name='depth_m', type='float64', unit='m', encoding='little-endian')],
                  conditions=dict(container_version=4, generation=19000, native_class='moExtrusion_c', schema=[64, 192],
                                  restrictions='single join, ordinary midplane end and complete typed owner graph'),
                  evaluations=evaluations, counterexamples=[], uncertainty=['training lacks a same-lineage depth edit and repeat save',
                  'second lineage was disclosed before this experiment; not blind', 'native reports/bundles are not in git',
                  'no native acceptance or write rule'], write_rule=False)
    write(args.output / 'Knowledge.json', record)
    print(json.dumps({'training_rows':len(training), 'negative_rows':len(negative), 'regression_rows':len(regression),
                      'validation_rows':len(validation), 'all_matched':all(r['matched'] for r in training+negative+regression+validation),
                      'replay_identical':True, 'validation_blind':False}))
    if not all(r['matched'] for r in validation):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
