# SPDX-License-Identifier: MIT
"""Compare the frozen principal-plane direction rule with directions measured by SOLIDWORKS, without running it."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
READER_REV = '1a79a30326a9d241f4a913b9d3ac23ccf77114a8'
SPLIT = ROOT / 're/automation/Acceptance/PrincipalBossDirection/Split.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked(entry):
    from RuleContract import pinned_bytes
    return pinned_bytes(entry['path'], entry['sha256'], ROOT)


def write(path, value):
    with path.open('x', encoding='utf-8') as out:
        json.dump(value, out, indent=2, sort_keys=True, allow_nan=False)
        out.write('\n')


def named(path):
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def loaded():
    base = ROOT / 're/automation'
    paths = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, '__file__', None)}
    return [dict(path=named(p), sha256=digest(p.read_bytes())) for p in sorted(paths) if p.is_relative_to(base) and p != Path(__file__).resolve()]


def unit(vector):
    length = math.hypot(*vector)
    if not length > 1e-6:
        raise ValueError('the measured body did not move')
    return [round(v / length, 7) + 0.0 for v in vector]


def from_section(measured, name):
    """P03 measured the sketch section's centre and the body's centre in world coordinates."""
    seen = measured['observations']['reopened_files'][name]
    sketch, = seen['sketches']
    if seen['open_status'] != {'errors': 0, 'warnings': 0} or seen['body_count'] != 1:
        raise ValueError('native reopen was not healthy: ' + name)
    return unit([b - s for b, s in zip(seen['center_of_mass_mm'], sketch['section_center_world_mm'], strict=True)])


def from_depth_edit(truth):
    """More depth moves the centre of mass along the extrusion. No plane, reader value or authoring flag is used."""
    rows = {r['case']: r for r in truth['cases']}
    before, edit, after = (rows[k] for k in ('control-before', 'variation', 'control-after'))
    same = lambda a, b: math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-15)
    if truth['status'] != 'completed' or not same(before['volume_m3'], after['volume_m3']) or not all(map(same, before['centroid_m'], after['centroid_m'])):
        raise ValueError('controls differ')
    if [k for k, v in before['parameters_mm'].items() if edit['parameters_mm'][k] != v] != ['depth']:
        raise ValueError('not a pure depth edit')
    grown = edit['volume_m3'] - before['volume_m3']
    return unit([1000 * math.copysign(1, grown) * (e - b) for e, b in zip(edit['centroid_m'], before['centroid_m'], strict=True)])


def from_author_pair(record, name):
    """One SOLIDWORKS process saved the same sketch at two depths and measured both."""
    if record['passed'] is not True or record['exit']['exit_code'] != 0 or not name.endswith(('Source.SLDPRT', 'EditedControl.SLDPRT')):
        raise ValueError('native author run was not healthy')
    stem = name.removesuffix('Source.SLDPRT').removesuffix('EditedControl.SLDPRT')
    first, second = (record['authored'][stem + n] for n in ('Source.SLDPRT', 'EditedControl.SLDPRT'))
    if any(r['body']['bodies'] != 1 or r['save_status'] != dict(saved=True, errors=0, warnings=0) for r in (first, second)) or first['profile_m'] != second['profile_m']:
        raise ValueError('the pair differs in more than depth')
    grown = second['body']['volume_m3'] - first['body']['volume_m3']
    return unit([1000 * math.copysign(1, grown) * (b - a) for a, b in zip(first['body']['centre_of_mass_m'], second['body']['centre_of_mass_m'], strict=True)])


def from_support_plane(measured, name):
    """SOLIDWORKS named the sketch's plane and measured the sketch points and the body in world coordinates."""
    seen = measured['observations']['reopened_files'][name]
    sketch, = seen['sketches']
    if seen['open_status'] != {'errors': 0, 'warnings': 0} or seen['body_count'] != 1 or seen['surface_body_count'] != 0:
        raise ValueError('native reopen was not healthy: ' + name)
    axis = {'Right Plane': 0, 'Top Plane': 1, 'Front Plane': 2}[sketch['support_name']]
    points = [v for e in sketch['entities'] for k, v in e.items() if k.endswith('_world_mm')]
    low, high = seen['bounds_mm'][axis], seen['bounds_mm'][axis + 3]
    near = lambda a, b: math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6)
    if not points or not all(near(p[axis], 0) for p in points) or near(low, 0) is near(high, 0) or not near(high - low, seen['parameter_bindings']['depth_mm']['value']):
        raise ValueError('the body does not extend from its sketch plane to one side by its depth: ' + name)
    return [(1.0 if near(low, 0) else -1.0) if i == axis else 0.0 for i in range(3)]


METHODS = {'section': from_section, 'depth_edit': lambda truth, name: from_depth_edit(truth), 'author_pair': from_author_pair, 'support_plane': from_support_plane}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    reader = args.reader.resolve(strict=True)
    git = lambda *a: subprocess.check_output(['git', '-C', str(reader), *a], text=True).strip()
    if git('rev-parse', 'HEAD') != READER_REV or git('status', '--porcelain', '--untracked-files=no'):
        raise ValueError('reader revision or working tree changed')
    sys.path[:0] = [str(p) for p in (reader / 'src', HERE, HERE.parent, HERE.parents[1], HERE.parents[2])]
    from PrincipalBossDirection import observe
    split = json.loads(SPLIT.read_bytes())
    # Only what the rule itself loads is its implementation; the checks around it may change without touching the rule.
    observe((ROOT / split['training'][0]['sources'][0]['path']).read_bytes())
    implementation = loaded()
    from RuleGate import agrees

    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    common = dict(schema_version=1, rule_id='principal-boss-direction-4', family='extrusion-direction', implementation=implementation,
                  rule_sha256=digest(json.dumps(implementation, sort_keys=True, separators=(',', ':')).encode()),
                  reader_revision=READER_REV, publication=False, native_acceptance='not_established')
    references, totals = [], {}

    def emit(name, role, lineage, rows):
        known = {p['path'] for p in implementation}
        pins = [p for p in loaded() if p['path'] not in known] + [dict(path=named(p), sha256=digest(p.read_bytes())) for p in (Path(__file__).resolve(), SPLIT)]
        value = dict(common, role=role, lineage=lineage, rows=rows, roster=list(dict.fromkeys(r['source_sha256'] for r in rows)), harness_and_dependencies=pins)
        if role == 'validation':
            value['validation_evidence'] = 'disclosed_disjoint'
        path = output / (name + '.json')
        write(path, value)
        references.append(dict(path=named(path), sha256=digest(path.read_bytes()), role=role))
        totals[name] = {str(k): sum(r['matched'] is k for r in rows) for k in (True, False, None)}

    def compare(role):
        rows, wrong = [], []
        for case in split[role]:
            truth = json.loads(checked(case['measurement']))
            for source in case['sources']:
                raw = checked(source)
                measured = METHODS[case['method']](truth, source['path'].rsplit('/', 1)[1])
                base = dict(source_sha256=source['sha256'], source_path=source['path'], measurement_sha256=case['measurement']['sha256'],
                            measurement_path=case['measurement']['path'], measured=measured, reason=None)
                try:
                    predicted = observe(raw)['direction']
                except (ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
                    rows.append(dict(base, field='direction', predicted=None, matched=None, reason='rule held: ' + str(error)))
                    continue
                rows.append(dict(base, field='direction', predicted=predicted, matched=agrees('direction', predicted, measured, 'unitless')))
                for field, value in (('wrong-reverse', [-v + 0.0 for v in predicted]), ('wrong-axis', predicted[1:] + predicted[:1])):
                    wrong.append(dict(base, field=field, predicted=value, matched=not agrees(field, value, measured, 'unitless')))
        return rows, wrong

    rows, wrong = compare('training')
    emit('Training', 'training', split['lineage']['training'], rows)
    emit('Negative', 'negative', split['lineage']['training'], wrong)
    if any(r['matched'] is not True for r in rows + wrong):
        raise SystemExit('training did not support the rule; validation was not opened: ' + json.dumps(totals))
    rows, _ = compare('regression')
    emit('Regression', 'regression', split['lineage']['regression'], rows)
    if any(r['matched'] is not True for r in rows):
        raise SystemExit('regression did not support the rule; validation was not opened: ' + json.dumps(totals))
    rows, _ = compare('validation')
    emit('Validation', 'validation', split['lineage']['validation'], rows)
    write(output / 'Knowledge.json', dict(common, status='candidate', write_rule=False, evaluations=references, counterexamples=[],
          statement='The only blind boss of a part extends along the normal of the principal plane its sketch references, reversed when moEndSpec_c f8c is set.',
          fields=[dict(name='direction', type='vector3', unit='unitless', encoding='typed datum normal signed by an i32le word')],
          conditions=dict(container_version=4, generation=19000, native_class='moExtrusion_c', schema=[64, 192],
                          restrictions='exactly one boss, single blind end, sketch on a principal plane, complete typed owner graph'),
          uncertainty=['all evidence was disclosed before this rule; it is not blind', 'this is the fourth validation set: two attempts were held and the third could not tell the rule from a constant answer; none gave a wrong direction',
                       'validation is one capture of ten thin walls, of which three do not point along +Z; training and regression cover all six directions',
                       'negatives are wrong answers on training parts; refusal of parts outside the scope is not measured by them',
                       'the axis comes from the sketch record, which belongs to another feature', 'no native acceptance or write rule']))
    print(json.dumps(totals, sort_keys=True))
    if totals['Validation']['True'] != len(rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
