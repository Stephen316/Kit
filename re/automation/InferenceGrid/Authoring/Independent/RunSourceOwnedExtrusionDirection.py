# SPDX-License-Identifier: MIT
"""Evaluate the precommitted direction entry against retained native evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
READER_REV = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'
FREEZE = '35472d494'
SPLIT = ROOT / 're/automation/Acceptance/SourceOwnedExtrusionDirection/DirectionSplit.json'
FORBIDDEN = ('v8', 'hiddencanaries', '/p05/', 'p05-', 'revolve', 'hidden-window')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe(path):
    path = (ROOT / path).resolve()
    if not path.is_relative_to(ROOT) or any(word in str(path).lower() for word in FORBIDDEN):
        raise ValueError('reserved or outside source: ' + str(path))
    return path


def checked(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError('hash changed: ' + str(path))
    return raw


def write(path, value):
    with path.open('x', encoding='utf-8') as out:
        json.dump(value, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')


def loaded():
    return [dict(path=path.relative_to(ROOT).as_posix(), sha256=digest(path.read_bytes()))
            for path in sorted({Path(m.__file__).resolve() for m in list(sys.modules.values())
                                if getattr(m, '__file__', None)})
            if path.is_relative_to(ROOT / 're/automation') and path != Path(__file__).resolve()]


def named(path):
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reader', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    reader = args.reader.resolve(strict=True)
    revision = subprocess.check_output(['git', '-C', str(reader), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(reader), 'status', '--porcelain', '--untracked-files=no'], text=True)
    if revision != READER_REV or dirty:
        raise ValueError('reader revision or working tree changed')
    for path in (reader / 'src', ROOT / 're/automation', ROOT / 're/automation/InferenceGrid',
                 ROOT / 're/automation/InferenceGrid/Authoring', HERE):
        sys.path.insert(0, str(path))
    from SourceOwnedExtrusionDirection import observe
    implementation = loaded()
    from IndependentExtrusion import artifact, load_manifest, measures
    from RetainedExtrusion import SameValues

    split = json.loads(SPLIT.read_bytes())
    excluded = {entry['source_sha256'] for entry in split['previously_inspected']}
    reports = {Path(ref['path']).name.removesuffix('-regression.json'):
               json.loads(checked(safe(ref['path']), ref['sha256'])) for ref in split['inputs']}
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    rule_hash = digest(json.dumps(implementation, sort_keys=True, separators=(',', ':')).encode())
    common = dict(schema_version=1, rule_id='source-owned-extrusion-direction', family='extrusion-direction',
                  rule_sha256=rule_hash, implementation=implementation, reader_revision=READER_REV,
                  publication=False, native_acceptance='not_established')
    refs, totals, observations = [], {}, {}
    source_sets = {}
    for role in ('training', 'validation', 'regression'):
        name = split['roles'][role]
        report = reports[name]
        selected = [r for r in report['rows'] if role != 'validation' or r['source_sha256'] not in excluded]
        if len(selected) != split['counts'][role] or len({r['source_sha256'] for r in selected}) != len(selected):
            raise ValueError('split roster changed: ' + role)
        source_sets[role] = {r['source_sha256'] for r in selected}
        if role == 'validation' and source_sets[role] & source_sets['training']:
            raise ValueError('training/validation source overlap')
        root, _, artifacts = load_manifest(name)
        rows, negatives = [], []
        for old in selected:
            source = safe(old['source_path'])
            measurement = safe(old['measurement_path'])
            if not source.is_relative_to(root) or not measurement.is_relative_to(root):
                raise ValueError('source outside campaign')
            raw = artifact(root, artifacts, str(source.relative_to(root)))
            gt_raw = artifact(root, artifacts, str(measurement.relative_to(root)))
            if digest(raw) != old['source_sha256'] or digest(gt_raw) != old['measurement_sha256']:
                raise ValueError('source or measurement pin differs')
            gt = json.loads(gt_raw)
            cases = {item['case']: item for item in gt['cases']}
            if (gt['status'] != 'completed' or gt['application'] != 'solidworks'
                    or set(cases) != {'control-before', 'control-after', 'variation'}
                    or not SameValues(measures(cases['control-before']), measures(cases['control-after']))
                    or not SameValues(cases['control-before']['parameters_mm'], cases['control-after']['parameters_mm'])
                    or cases[source.stem]['sha256'] != old['source_sha256']):
                raise ValueError('native measurement or control binding differs')
            try:
                observation = observe(raw)
                predicted, reason = observation['direction'], None
            except (ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError) as exc:
                observation, predicted, reason = None, None, str(exc) or type(exc).__name__
            # These sidecars contain centroid and mass, but no measured sketch plane or frame.
            # A decoded plane or a plane inferred from the prediction cannot make it independent.
            why = 'native sketch plane origin and normal were not measured; centroid sign is undecidable independently'
            if reason:
                why = 'candidate held: ' + reason + '; ' + why
            base = dict(source_sha256=old['source_sha256'], measurement_sha256=old['measurement_sha256'],
                        source_path=old['source_path'], measurement_path=old['measurement_path'])
            rows.append(dict(base, field='direction', predicted=predicted, measured=None, matched=None, reason=why))
            observations[old['source_sha256']] = dict(role=role, candidate=observation,
                native_centroid_mm=measures(cases[source.stem])['center_of_mass_mm'])
            if role == 'training':
                for field, alternative in (('wrong-reverse', [-v for v in predicted] if predicted else None),
                                           ('wrong-axis', [predicted[2], predicted[1], predicted[0]] if predicted else None)):
                    negatives.append(dict(base, field=field, predicted=alternative, measured=None, matched=None,
                                          reason='not separated: ' + why))
        def emit(label, cohort, values):
            dependencies = [item for item in loaded() if item['path'] not in {i['path'] for i in implementation}]
            dependencies += [dict(path=Path(__file__).resolve().relative_to(ROOT).as_posix(),
                                  sha256=digest(Path(__file__).read_bytes())),
                             dict(path=SPLIT.relative_to(ROOT).as_posix(), sha256=digest(SPLIT.read_bytes()))]
            dependencies += split['inputs']
            evaluation = dict(common, role=label, lineage=cohort, rows=values,
                              roster=list(dict.fromkeys(row['source_sha256'] for row in values)),
                              manifest=dict(path=(root / 'Manifest.json').relative_to(ROOT).as_posix(),
                                            sha256=digest((root / 'Manifest.json').read_bytes())),
                              harness_and_dependencies=dependencies)
            if label == 'validation':
                evaluation['validation_evidence'] = 'disclosed_disjoint'
            path = output / (label.capitalize() + '.json')
            write(path, evaluation)
            refs.append(dict(path=named(path), sha256=digest(path.read_bytes()), role=label))
            totals[label] = dict(rows=len(values), matched=sum(r['matched'] is True for r in values),
                                 held=sum(r['matched'] is None for r in values),
                                 contradicted=sum(r['matched'] is False for r in values))
        emit(role, name, rows)
        if role == 'training':
            emit('negative', name, negatives)
    if source_sets['validation'] & source_sets['regression']:
        raise ValueError('regression/validation source overlap')
    write(output / 'Experiment.json', dict(freeze_commit=FREEZE, counts=totals, observations=observations,
          measurement_limit='Native mass centroids lack independently measured sketch-plane origin and normal.',
          publication=False, native_acceptance='not_established'))
    record = dict(common, statement='A single local blind boss effective direction is its typed frame axis signed by the owned reverse word.',
                  status='candidate', fields=[dict(name='direction', type='vector3', unit='unitless', encoding='typed frame and i32le')],
                  conditions=dict(container_version=4, generation=19000, native_class='moExtrusion_c', schema=[64, 192],
                                  restrictions='exactly one join, single blind local boss and complete typed owner graph'),
                  evaluations=refs, counterexamples=[], uncertainty=['native sidecars lack independently measured sketch plane frames',
                  'all campaigns are disclosed', 'no native acceptance or write rule'], write_rule=False)
    write(output / 'Knowledge.json', record)
    print(json.dumps(totals, sort_keys=True))


if __name__ == '__main__':
    main()
