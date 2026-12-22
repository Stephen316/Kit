# SPDX-License-Identifier: MIT
"""Freeze-aware training, regression and one-window validation for extrusion v2."""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import IndependentExtrusion as old
import RetainedExtrusion as v1
import RetainedExtrusionV2 as v2

ROOT = old.ROOT
HERE = Path(__file__).resolve().parent
REVISION = old.REVISION
REL = 're/automation/InferenceGrid/Authoring/Independent/'
FILES = [REL + x for x in ('RetainedExtrusionV2.py', 'RetainedExtrusion.py', 'SketchExternalRef.py', 'RunRetainedExtrusionV2.py', 'IndependentExtrusion.py', 'GapRanking.py')]
FILES += ['re/automation/ReaderEvidence.py', 're/automation/Records.py', 're/automation/InferenceGrid/Authoring/WorkingFiles.py']
FILES += ['re/automation/NativeAcceptance/' + x + '.py' for x in ('CompareDocument', 'NeutralBrep', 'NeutralSemantics', 'SolidWorksProjection')]
HYPOTHESES = ('reversed_direction', 'wrong_support_plane', 'join_versus_cut', 'depth_ignored')
TRAINING = {'P03': ('solidworks-db1390476325', 'f2308ae749f3d739746301873a49e997e2cf494f9d459e954403b66b17e22a94'),
            'P04': ('solidworks-c1986308375a', '7fd2fffa3c690998753a80cab81da2f1c2446c9fcec39574e3983a7f4345cae5')}
OUT = ROOT / 're/automation/Acceptance/RetainedExtrusionV2'


def implementation():
    return [dict(path=p, sha256=old.digest((ROOT / p).read_bytes())) for p in FILES]


def binding():
    impl = implementation()
    raw = json.dumps(dict(implementation=impl, reader_revision=REVISION), sort_keys=True, separators=(',', ':')).encode()
    return dict(implementation=impl, reader_revision=REVISION, rule_sha256=old.digest(raw))


def common(role, lineage):
    return dict(schema_version=1, rule_id='retained-rectangular-extrusion-v2', family='extrusion', role=role,
                lineage=lineage, publication=False, native_acceptance='not_established', **binding())


def save(name, report):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    with path.open('x') as stream:
        json.dump(report, stream, sort_keys=True, separators=(',', ':'), allow_nan=False)
        stream.write('\n')


def verify_freeze():
    for path in FILES:
        current = (ROOT / path).read_bytes()
        committed = subprocess.check_output(['git', 'show', 'HEAD:' + path], cwd=ROOT)
        old.check(current == committed, 'uncommitted frozen file: ' + path)
    revision = subprocess.check_output(['git', '-C', '/tmp/reader753', 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', '/tmp/reader753', 'status', '--porcelain', '--', 'src'])
    old.check(revision == REVISION and not dirty, 'reader revision or source changed')
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def row(source_path, measurement_path, source, measurement, field, pred, measured, matched, reason=None):
    return dict(source_path=source_path, measurement_path=measurement_path, source_sha256=source,
                measurement_sha256=measurement, field=field, predicted=pred, measured=measured,
                matched=matched, reason=reason)


def train():
    for recipe, (folder, pin) in TRAINING.items():
        path = ROOT / 're/automation/PairedCaptures' / recipe / folder
        expected = json.loads((ROOT / 're/automation/Acceptance/RetainedExtrusion' / (recipe + '.json')).read_bytes())
        raws = {v1.sha(p.read_bytes()): p.read_bytes() for p in path.glob('*.SLDPRT')}
        v1.predict = lambda doc, hypothesis, baseline: v2.predict(raws[doc['source']['sha256']], doc, hypothesis, baseline)
        actual = v1.run(path, pin, Path('/tmp/full2/Output'), REVISION)
        old.check(all(actual[k] == expected[k] for k in ('controls', 'status', 'rejected_hypotheses', 'surviving_hypotheses')), recipe + ' differs from v1')
        positives, negatives = [], []
        measurement_path = str((path / 'measurements.json').relative_to(ROOT))
        for control in actual['controls']:
            source_path = str((path / control['control']).relative_to(ROOT))
            c = control['comparisons']
            positives.append(row(source_path, measurement_path, control['source_sha256'], actual['measurement_sha256'],
                                 'native_checks', {k: v['predicted'] for k, v in c['reader']['checks'].items()}, {k: v['measured'] for k, v in c['reader']['checks'].items()}, c['reader']['matched']))
            for h in HYPOTHESES:
                r = c[h]
                negatives.append(row(source_path, measurement_path, control['source_sha256'], actual['measurement_sha256'],
                                     h, {k: r['predicted'][k] for k in ('volume_mm3', 'center_of_mass_mm')}, {k: control['measured'][k] for k in ('volume_mm3', 'center_of_mass_mm')}, not r['matched'], 'separated' if not r['matched'] else 'not separated'))
        for role, rows in [('training', positives), ('negative', negatives)]:
            report = common(role, recipe.lower()); report.update(roster=[r['source_sha256'] for r in positives], rows=rows)
            save(recipe.lower() + '-' + role + '.json', report)
        print(recipe, 'matched', len(positives), 'separated', {h: sum(r['field'] == h and r['matched'] for r in negatives) for h in HYPOTHESES}, flush=True)


def prediction(raw, doc, h, baseline):
    result = v2.predict(raw, doc, h, baseline)
    old.check(len(result['features']) == 1 and result['features'][0]['end_condition'] == 'blind', 'area requires a single blind box')
    f = result['features'][0]
    if f['operation'] != 'create':
        return dict(volume_mm3=result['volume_mm3'], area_mm2=None, center_of_mass_mm=result['center_of_mass_mm'])
    lengths = sorted(math.dist(*line['ends']) for line in f['world_curves'])
    old.check(len(lengths) == 4 and all(x > 0 for x in lengths) and v1.SameValues(lengths[0], lengths[1]) and v1.SameValues(lengths[2], lengths[3]), 'invalid rectangular box')
    a, b, depth = lengths[0], lengths[2], f['depth_mm']
    return dict(volume_mm3=result['volume_mm3'], area_mm2=2*(a*b+a*depth+b*depth), center_of_mass_mm=result['center_of_mass_mm'])


def regression():
    freeze = verify_freeze()
    source_paths = {}
    for name in old.CAMPAIGNS:
        root, manifest, _ = old.load_manifest(name)
        for case in manifest['cases']:
            for f in case.get('decodes', []) if name == 'feature-ladders-2026' else case.get('files', []):
                if f.get('native_path', '').lower().endswith('.sldprt'):
                    source_paths[f['source_sha256']] = root / f['native_path']
    reads = old.read_index(Path('/tmp/ladder/Output'))
    training = {r['source_sha256'] for recipe in TRAINING for r in json.loads((OUT / (recipe.lower()+'-training.json')).read_bytes())['rows']}
    class Proxy:
        SameValues = staticmethod(v1.SameValues)
        predict = staticmethod(lambda doc, h, b: v2.predict(source_paths[doc['source']['sha256']].read_bytes(), doc, h, b))
    old.frozen = Proxy
    old.HYPOTHESES = HYPOTHESES
    old.prediction = lambda doc, h, b: prediction(source_paths[doc['source']['sha256']].read_bytes(), doc, h, b)
    all_sources = set()
    for name in old.CAMPAIGNS:
        result, negative = old.evaluate(name, reads, training)
        eligible = [r for r in result['rows'] if not (r['reason'] or '').startswith('excluded:')]
        roster = [r['source_sha256'] for r in eligible]
        old.check(not set(roster) & all_sources, 'duplicate regression source')
        all_sources.update(roster)
        provenance = result['provenance']
        camp = Path(old.CAMPAIGNS[name][0])
        for rows in (eligible, negative['rows']):
            for r in rows:
                if r['source_sha256'] in roster:
                    info = provenance[r['source_sha256']]
                    r['source_path'] = str(camp / info['path'])
                    r['measurement_path'] = str(camp / info['measurement_path']) if info['measurement_path'] else None
        negatives = [r for r in negative['rows'] if r['source_sha256'] in roster]
        for r in negatives:
            r['hypothesis'] = r['field'].split('.')[0]
            r['separation'] = 'separated' if r['matched'] is True else 'not separated'
        for role, rows in [('regression', eligible), ('negative', negatives)]:
            report = common(role, name); report.update(roster=roster, rows=rows, freeze_commit=freeze)
            save(name + '-' + role + '.json', report)
        counts = Counter('held' if r['matched'] is None else 'matched' if r['matched'] else 'mismatched' for r in eligible)
        separated = {h: sum(r['matched'] is True and r['hypothesis'] == h for r in negatives) for h in HYPOTHESES}
        print(name, dict(counts), 'separated', separated, flush=True)
    old.check(len(all_sources) == 213, 'expected 213 qualified regression sources')



def dictionaries(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from dictionaries(child)
    elif isinstance(value, list):
        for child in value:
            yield from dictionaries(child)


def native_measurement(data, source):
    candidates = []
    for item in dictionaries(data):
        values = list(item.values())
        if source.name not in values and old.digest(source.read_bytes()) not in values:
            continue
        for item2 in dictionaries(item):
            if all(k in item2 for k in ('volume_m3', 'area_m2', 'centroid_m')):
                candidates.append(old.measures(item2))
            elif all(k in item2 for k in ('volume_mm3', 'area_mm2', 'center_of_mass_mm')):
                values2 = {k: item2[k] for k in old.FIELDS}
                flat = [values2['volume_mm3'], values2['area_mm2'], *values2['center_of_mass_mm']]
                old.check(len(flat) == 5 and all(type(v) in (int, float) and math.isfinite(v) for v in flat) and min(flat[:2]) > 0, 'invalid native values')
                candidates.append(values2)
    old.check(candidates and all(v == candidates[0] for v in candidates), 'missing or ambiguous independently source-bound native mass measurement')
    return candidates[0]


def validation():
    freeze = verify_freeze()
    for name in old.CAMPAIGNS:
        old.check((OUT / (name + '-regression.json')).is_file(), 'regression must precede validation')
    marker = OUT / 'native-placement-2026-hidden-window-validation.json'
    old.check(not marker.exists(), 'validation already attempted')
    folder = ROOT / 're/NativePlacement2026/HiddenCanaries/solidworks'
    sources = sorted(p for p in folder.rglob('*') if p.is_file() and p.suffix.lower() == '.sldprt')
    sidecars = sorted(p for p in folder.rglob('*') if p.is_file() and p.name.lower() == 'measurements.json')
    roster = [old.digest(p.read_bytes()) for p in sources]
    rows = []
    report = common('validation', 'native-placement-2026-hidden-window')
    report.update(freeze_commit=freeze, roster=roster, rows=rows,
                  disclosure='Three files, same rectangular shape family and same authoring style; rule and runner committed before regression, followed by this one hidden-window evaluation.')
    try:
        old.check(len(sources) == 3 and len(set(roster)) == 3 and sidecars, 'expected exactly three distinct sources and native measurements')
        old.check(not any(set(roster) & set(json.loads((OUT / (n+'-regression.json')).read_bytes())['roster']) for n in old.CAMPAIGNS), 'validation overlaps regression')
        training = {r['source_sha256'] for recipe in TRAINING for r in json.loads((OUT / (recipe.lower()+'-training.json')).read_bytes())['rows']}
        old.check(not set(roster) & training, 'validation overlaps training')
        raw_sidecars = {p: p.read_bytes() for p in sidecars}
        data = {p: json.loads(raw) for p, raw in raw_sidecars.items()}
        for source, source_hash in zip(sources, roster):
            matched_sidecars = []
            for path, content in data.items():
                try:
                    matched_sidecars.append((path, native_measurement(content, source)))
                except (KeyError, TypeError, ValueError):
                    pass
            old.check(len(matched_sidecars) == 1, 'source has no unique native measurement')
            measure_path, measured = matched_sidecars[0]
            old.check('solidworks' in json.dumps(data[measure_path]).lower(), 'native measurement application provenance missing')
            temp = Path('/tmp') / ('retained-v2-hidden-' + source_hash + '.json')
            old.check(not temp.exists(), 'hidden strict output already exists')
            command = [sys.executable, '-I', '-B', str(ROOT / 're/automation/InferenceGrid/Authoring/WorkingFiles.py'), str(source), str(source.parent), str(temp), '1', source_hash, '1']
            run = subprocess.run(command, cwd='/tmp/reader753', capture_output=True, text=True, timeout=600)
            old.check(run.returncode == 0 and temp.is_file(), 'strict reader failed: ' + run.stderr[-300:])
            doc = json.loads(temp.read_bytes())
            old.check(doc['source']['sha256'] == source_hash and old.digest(source.read_bytes()) == source_hash, 'strict source binding changed')
            try:
                pred = prediction(source.read_bytes(), doc, 'reader', None)
                matched = v1.SameValues(pred, measured)
                reason = None
            except (KeyError, ValueError, TypeError, IndexError, ZeroDivisionError) as exc:
                pred, matched, reason = None, None, 'prediction held: ' + str(exc)
            rows.append(row(str(source.relative_to(ROOT)), str(measure_path.relative_to(ROOT)), source_hash,
                            old.digest(raw_sidecars[measure_path]), 'box_properties', pred, measured, matched, reason))
        old.check(all((ROOT/r['source_path']).read_bytes() and old.digest((ROOT/r['source_path']).read_bytes()) == r['source_sha256'] and old.digest((ROOT/r['measurement_path']).read_bytes()) == r['measurement_sha256'] for r in rows), 'validation inputs changed')
    except (KeyError, ValueError, TypeError, IndexError, OSError, subprocess.SubprocessError) as exc:
        report['failure'] = str(exc)
        for source, source_hash in zip(sources, roster):
            if not any(r['source_sha256'] == source_hash for r in rows):
                rows.append(row(str(source.relative_to(ROOT)), None, source_hash, None, 'box_properties', None, None, None, 'validation failed: ' + str(exc)))
    save(marker.name, report)
    counts = Counter('held' if r['matched'] is None else 'matched' if r['matched'] else 'mismatched' for r in rows)
    print('hidden validation', dict(counts), 'failure', report.get('failure'), flush=True)
    if report.get('failure') or any(r['matched'] is not True for r in rows):
        raise SystemExit(1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=('training', 'regression', 'validation'))
    args = parser.parse_args()
    if args.mode == 'training': train()
    elif args.mode == 'regression': regression()
    else: validation()


if __name__ == '__main__':
    main()
