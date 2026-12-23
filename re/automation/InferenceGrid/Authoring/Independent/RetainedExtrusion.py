# SPDX-License-Identifier: MIT
"""Compare disclosed retained rectangular extrusion controls without invoking CAD."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from NativeAcceptance.CompareDocument import SameValues, UnorderedEqual
sys.path.insert(0, str(Path(__file__).resolve().parent))
from GapRanking import FOLDERS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_bytes()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def vec(v):
    values = [v[k] for k in ('x', 'y', 'z')]
    require(all(type(n) in (int, float) and math.isfinite(n) for n in values), 'nonfinite vector')
    return values


def signed_axis(v):
    require(len(v) == 3 and sum(abs(x) == 1 for x in v) == 1 and all(x in (-1, 0, 1) for x in v), 'only axis-aligned frames supported')
    return next((i, int(x)) for i, x in enumerate(v) if x)


def rectangle(sketch, frame):
    t = frame['transform']
    origin, xaxis, yaxis, normal = (vec(t[k]) for k in ('origin', 'x_axis', 'y_axis', 'z_axis'))
    require(len({signed_axis(a)[0] for a in (xaxis, yaxis, normal)}) == 3, 'invalid frame')
    lines = [e for e in sketch['entities']['$tuple'] if not e['construction'] and e['geometry']['$type'] == 'LineGeometry']
    others = [e for e in sketch['entities']['$tuple'] if not e['construction'] and e['geometry']['$type'] not in ('LineGeometry', 'PointGeometry')]
    require(len(lines) == 4 and not others, 'only four-line rectangular profiles supported')
    points = []
    segments = []
    for line in lines:
        ends = []
        for key in ('start', 'end'):
            p = line['geometry'][key]
            u, v = p['x'], p['y']
            require(all(type(n) in (int, float) and math.isfinite(n) for n in (u, v)), 'invalid profile coordinate')
            points.append((u, v))
            ends.append([origin[i] + u*xaxis[i] + v*yaxis[i] for i in range(3)])
        segments.append({'ends': sorted(ends), 'construction': False})
    xs, ys = sorted(set(p[0] for p in points)), sorted(set(p[1] for p in points))
    require(len(xs) == len(ys) == 2 and len(set(points)) == 4 and all(points.count(p) == 2 for p in set(points)), 'invalid rectangle vertices')
    expected = {frozenset(((xs[0], ys[0]), (xs[1], ys[0]))), frozenset(((xs[0], ys[1]), (xs[1], ys[1]))), frozenset(((xs[0], ys[0]), (xs[0], ys[1]))), frozenset(((xs[1], ys[0]), (xs[1], ys[1])))}
    require({frozenset(points[i:i+2]) for i in range(0, 8, 2)} == expected, 'invalid rectangle edges')
    world = [p for seg in segments for p in seg['ends']]
    return [[min(p[i] for p in world), max(p[i] for p in world)] for i in range(3)], segments


def box_volume(box):
    return math.prod(max(0, hi-lo) for lo, hi in box)


def center(box):
    return [(lo+hi)/2 for lo, hi in box]


def intersect(a, b):
    return [[max(x[0], y[0]), min(x[1], y[1])] for x, y in zip(a, b)]


def predict(doc, hypothesis, baseline):
    sketches = {s['id']: s for s in doc['sketches']['$tuple']}
    planes = {p['id']: p for p in doc['support_planes']['$tuple']}
    features = [f for f in doc['feature_timeline']['$tuple'] if (f.get('definition') or {}).get('$type') == 'ExtrusionFeature' and not f['suppressed']]
    require(1 <= len(features) <= 2, 'only one or two extrusions supported')
    # Any other active body feature would change the measured solid without being predicted.
    other = [f['name'] for f in doc['feature_timeline']['$tuple'] if not f['suppressed'] and f not in features
             and f['kind']['value'] != 'reference' and f['attributes'].get('native_type') not in FOLDERS]
    require(not other, 'unaccounted active features: ' + ', '.join(sorted(other))[:200])
    body = None
    result = []
    for index, f in enumerate(features):
        target = index == len(features)-1
        definition = f['definition']
        require(definition['symmetric'] is False and definition['second_end_condition'] is None
                and definition['offset'] is None and definition['draft_angle'] is None
                and type(definition['reversed']) is bool, 'unsupported extrusion options')
        sketch = sketches[f['sketch_id']]
        frame = planes[sketch['support_plane_id']]
        if target and hypothesis == 'wrong_support_plane':
            original_axis = signed_axis(vec(frame['transform']['z_axis']))[0]
            alternatives = [p for p in planes.values() if p.get('attributes', {}).get('principal') and signed_axis(vec(p['transform']['z_axis']))[0] != original_axis]
            require(alternatives, 'no competing support frame')
            frame = alternatives[0]
        profile, segments = rectangle(sketch, frame)
        direction = vec(definition['direction'])
        if target and hypothesis == 'wrong_support_plane':
            direction = vec(frame['transform']['z_axis'])
        axis, sign = signed_axis(direction)
        require(axis == signed_axis(vec(frame['transform']['z_axis']))[0], 'direction not normal to profile')
        if definition['reversed']:
            sign = -sign
        if target and hypothesis == 'reversed_direction':
            sign = -sign
        effective = [0, 0, 0]; effective[axis] = sign
        operation = f['operation']['value']
        if target and hypothesis == 'join_versus_cut':
            operation = 'cut' if operation in ('create', 'join') else 'join'
        end = definition['end_condition']['value']
        if end == 'blind':
            length = definition['length']; require(length and length['unit'] == 'mm', 'missing blind depth')
            depth = length['value']
            if target and hypothesis == 'depth_ignored':
                depth = baseline
            require(type(depth) in (int, float) and math.isfinite(depth) and depth > 0, 'invalid depth')
        elif end == 'through_all':
            require(body is not None, 'through-all requires target body')
            depth = max(0, (body[axis][1] - profile[axis][0]) if sign > 0 else (profile[axis][0] - body[axis][0]))
        else:
            raise ValueError('unsupported end condition')
        sweep = [p[:] for p in profile]
        start = profile[axis][0]
        sweep[axis] = sorted((start, start + sign*depth))
        volume = box_volume(sweep)
        if body is None:
            if operation == 'create':
                body = sweep; mass = volume; moment = [volume*x for x in center(sweep)]
            elif operation == 'cut':
                mass = 0; moment = [0, 0, 0]
            else:
                raise ValueError('first operation is not create')
        else:
            overlap = intersect(body, sweep); ov = box_volume(overlap)
            if operation == 'cut':
                mass -= ov; moment = [moment[i] - ov*center(overlap)[i] for i in range(3)]
            elif operation == 'join':
                mass += volume-ov; moment = [moment[i] + volume*center(sweep)[i] - ov*center(overlap)[i] for i in range(3)]
            else:
                raise ValueError('unsupported boolean operation')
        result.append(dict(name=f['name'], sketch=sketch['name'], plane=frame['name'], direction=effective,
                           operation=operation, end_condition=end, depth_mm=depth, world_curves=segments))
    return dict(volume_mm3=mass, center_of_mass_mm=[x/mass for x in moment] if mass else None, features=result)


def native_compare(pred, observation):
    require(observation['open_status'] == {'errors': 0, 'warnings': 0}, 'unhealthy reopen')
    require(observation['body_count'] == 1, 'native body count is not one')
    checks = {'volume_mm3': {'predicted': pred['volume_mm3'], 'measured': observation['volume_mm3']},
              'center_of_mass_mm': {'predicted': pred['center_of_mass_mm'], 'measured': observation['center_of_mass_mm']}}
    for f in pred['features']:
        matches = [s for s in observation['sketches'] if s['name'] == f['sketch']]
        rows = [r for r in observation['feature_tree'] if r['name'] == f['name']]
        require(len(matches) == len(rows) == 1, 'missing or ambiguous native feature or sketch')
        s, row = matches[0], rows[0]
        require(not row['suppressed'] and not row['error_code'] and not row['warning'] and row['operation'], 'unhealthy native feature')
        require(len(s['entities']) == 4 and all(e['type'] == 0 and e['construction'] is False for e in s['entities']), 'native sketch is not a four-line rectangle')
        native_curves = [{'ends': sorted([e['start_world_mm'], e['end_world_mm']]), 'construction': e['construction']} for e in s['entities'] if e['type'] == 0]
        checks[f['name'] + '.world_curves'] = {'predicted': f['world_curves'], 'measured': native_curves,
                                               'matched': UnorderedEqual(f['world_curves'], native_curves, unique=True)}
        if s['support_name'] is not None:
            checks[f['name'] + '.support_plane'] = {'predicted': f['plane'], 'measured': s['support_name']}
        native_operation = 'cut' if row['type'] == 'ICE' else 'create' if row['type'] == 'Extrusion' else None
        require(native_operation is not None, 'unknown native extrusion type')
        checks[f['name'] + '.operation'] = {'predicted': f['operation'], 'measured': native_operation}
        transform = s['model_to_sketch_transform']; require(len(transform) == 16, 'missing native sketch frame')
        normal = [transform[i] for i in (2, 5, 8)]
        sign = (-1 if row['operation']['reverse_direction'] else 1) * (-1 if native_operation == 'cut' else 1)
        checks[f['name'] + '.direction'] = {'predicted': f['direction'], 'measured': [sign*x for x in normal]}
        checks[f['name'] + '.end_condition'] = {'predicted': f['end_condition'], 'measured': {0:'blind', 1:'through_all'}.get(row['operation']['end_condition'])}
        if f['end_condition'] == 'blind':
            checks[f['name'] + '.depth_mm'] = {'predicted': f['depth_mm'], 'measured': row['operation']['depth_m']*1000}
    for c in checks.values():
        if 'matched' not in c:
            c['matched'] = SameValues(c['predicted'], c['measured'])
    return checks


def run(folder, receipt_pin, reads, reader_revision):
    receipt_path = folder/'receipt.json'; measurement_path = folder/'measurements.json'
    receipt_raw = read(receipt_path); require(sha(receipt_raw) == receipt_pin, 'receipt hash changed')
    receipt = json.loads(receipt_raw); measured_raw = read(measurement_path)
    require(sha(measured_raw) == receipt['measurement_receipt_sha256'], 'measurement hash changed')
    measured = json.loads(measured_raw); rows = receipt['native_files']; recipe = receipt['recipe_id']
    require(recipe in ('P03', 'P04') and measured['recipe_id'] == recipe and not receipt['errors'] and not measured['errors'] and rows and rows == measured['saves'], 'invalid capture receipt')
    names = [r['file'] for r in rows]; require(len(names) == len(set(names)) and all(Path(n).name == n for n in names), 'duplicate or unsafe source name')
    require(receipt['measurements'] == 'measurements.json' and measured['application'].startswith('SOLIDWORKS')
            and measured['exact_application_build'] and measured['authoring_process_id'] != measured['reopen_process_id'],
            'capture provenance incomplete')
    all_observations = measured['observations']
    stock = sha(read(ROOT.parents[1]/'re/solidworks/examples/.SLDPRT/example.SLDPRT'))
    controls = [all_observations[k] for k in ('healthy_control_before', 'healthy_control_after')]
    for control in controls:
        require(control['native_sha256'] == stock and control['body_count'] > 0 and control['volume_mm3'] > 0
                and not any(control['open_status'].values()), 'unhealthy bracket control')
    require(all(SameValues(controls[0][key], controls[1][key]) for key in ('body_count','volume_mm3','center_of_mass_mm','configuration')), 'bracket controls differ')
    observations = all_observations['reopened_files']; require(set(names) == set(observations), 'dropped or extra control')
    disk = {p.name for p in folder.glob('*.SLDPRT')}; require(disk == set(names), 'missing or extra source control')
    for phase in ('a', 'b'):
        require(sum(n.endswith('-baseline-'+phase+'.SLDPRT') for n in names) == 1, 'missing repeat control')
    indexed = {}
    for path in reads.glob('*/receipt.json'):
        r = json.loads(read(path)); key = r.get('sha256')
        if key in {row['sha256'] for row in rows}:
            require(key not in indexed, 'duplicate reader source')
            indexed[key] = (r, path.parent)
    documents = {}; snapshots = [(receipt_path, receipt_raw), (measurement_path, measured_raw)]
    for row in rows:
        path = folder/row['file']; raw = read(path)
        require(sha(raw) == row['sha256'] and len(raw) == row['size_bytes'] and not row['save_errors'] and not row['save_warnings'], 'source hash or save status changed')
        require(row['sha256'] in indexed, 'missing neutral document')
        rr, directory = indexed[row['sha256']]; doc_raw = read(directory/'document.json')
        require(rr['revision'] == reader_revision and rr['strict'] is True and not rr['errors'] and sha(doc_raw) == rr['document'], 'reader revision or document hash changed')
        doc = json.loads(doc_raw); require(doc['source']['sha256'] == row['sha256'], 'neutral source mismatch')
        documents[row['file']] = (doc, sha(doc_raw), sha(read(directory/'receipt.json')))
        snapshots.extend(((path,raw),(directory/'document.json',doc_raw),(directory/'receipt.json',read(directory/'receipt.json'))))
    baseline_name, = [n for n in names if n.endswith('-baseline-a.SLDPRT')]
    baseline_doc = documents[baseline_name][0]
    base_features = [f for f in baseline_doc['feature_timeline']['$tuple'] if (f.get('definition') or {}).get('$type') == 'ExtrusionFeature' and not f['suppressed']]
    require(base_features and base_features[-1]['definition']['length'], 'baseline depth missing')
    baseline = base_features[-1]['definition']['length']['value']
    hypotheses = ('reader', 'reversed_direction', 'wrong_support_plane', 'join_versus_cut', 'depth_ignored')
    results = []; rejected = {h: [] for h in hypotheses}; surviving = []
    for row in rows:
        name = row['file']; doc, doc_hash, read_hash = documents[name]; native = observations[name]
        comparisons = {}
        for h in hypotheses:
            pred = predict(doc, h, baseline)
            if h == 'reader':
                checks = native_compare(pred, native)
                comparisons[h] = {'predicted': pred, 'checks': checks, 'matched': all(c['matched'] for c in checks.values())}
            else:
                checks = {'volume_mm3': SameValues(pred['volume_mm3'], native['volume_mm3']), 'center_of_mass_mm': SameValues(pred['center_of_mass_mm'], native['center_of_mass_mm'])}
                comparisons[h] = {'predicted': pred, 'checks': checks, 'matched': all(checks.values())}
            if not comparisons[h]['matched']:
                rejected[h].append(name)
        results.append(dict(control=name, source_sha256=row['sha256'], neutral_sha256=doc_hash, reader_receipt_sha256=read_hash, measured={'body_count':native['body_count'], 'volume_mm3':native['volume_mm3'], 'center_of_mass_mm':native['center_of_mass_mm']}, comparisons=comparisons))
    require(all(read(p) == data for p, data in snapshots), 'input changed during comparison')
    surviving = [h for h in hypotheses if not rejected[h]]
    status = 'contradicted' if rejected['reader'] else 'ambiguous' if len(surviving) > 1 else 'supported'
    return dict(schema_version=1, recipe=recipe, capture_receipt_sha256=receipt_pin, measurement_sha256=sha(measured_raw), stock_control_sha256=stock, reader_revision=reader_revision,
                rule_sha256=sha(read(Path(__file__))), controls=results, rejected_hypotheses={h:v for h,v in rejected.items() if v}, surviving_hypotheses=surviving,
                status=status, disclosed_controls=True, hypothesis_scope='last extrusion; wrong plane is first other principal frame; ignored depth uses baseline blind depth',
                numerical_comparison='NativeAcceptance.CompareDocument.SameValues: relative 1e-9, absolute 1e-6',
                publication=False, native_acceptance='not_established')


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('folder', type=Path); parser.add_argument('--receipt-sha256', required=True)
    parser.add_argument('--reads', required=True, type=Path); parser.add_argument('--reader-revision', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    require(not args.output.exists() and not args.output.is_symlink(), 'output must not exist')
    result = run(args.folder, args.receipt_sha256, args.reads, args.reader_revision)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False); stream.write('\n')
    print(json.dumps({'recipe':result['recipe'], 'status':result['status'], 'controls':len(result['controls']), 'surviving':result['surviving_hypotheses']}))
    return 0 if result['status'] in ('supported', 'ambiguous') else 3


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, KeyError, TypeError, ValueError, IndexError) as exc:
        sys.exit('retained extrusion refused: ' + str(exc))
