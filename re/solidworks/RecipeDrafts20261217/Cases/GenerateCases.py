# SPDX-License-Identifier: MIT
"""Generate a conservative, explicitly partial offline case proposal."""
import argparse
import hashlib
import json
import random
import re
import subprocess
from fractions import Fraction
from pathlib import Path

from CheckFeasibility import build_report

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = HERE.parents[3]
REVISION = 'aeccd708818bce5b566d24926e7d8e5df073d6c1'
SEED = 20261217
REAL_UNITS = {'mm', 'degree', 'degrees', 'deg', 's', 'mm/s', 'µm', '°C', 'N', 'N/m', 'N*s/m', 'N*m', 'MPa', 'kg', 'g', 'kg/m³', 'm/s', 'm/s^2', 'mm/revolution', 'fraction', 'percent', '%', 'ratio', 'dimensionless', 'sheet length / model length', 'mm on sheet', 'km', 'USD/kg'}
INTEGER_UNITS = {'count', 'integer', 'sheets', 'layers', 'instances', 'notes', 'faces', 'places', 'saves', 'markers', 'cycles', 'bytes'}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def fraction(value):
    return Fraction(str(value))


def allowed(value, seen):
    value = fraction(value)
    seen = {fraction(item) for item in seen}
    return value not in seen and all(value != (a + b) / 2 and value != 2 * a - b for a in seen for b in seen if a != b)


def number(value):
    return round(float(value), 10)


def proposals(scope, control, examples, seed):
    low, high = fraction(control['min']), fraction(control['max'])
    if low >= high:
        raise ValueError('non-increasing bounds')
    rng = random.Random(int.from_bytes(hashlib.sha256(f'{seed}:{scope}'.encode()).digest(), 'big'))
    points = [control['min'], control['max']]
    for _ in range(10000):
        if len(points) == 8:
            break
        v = number(low + (high - low) * Fraction(rng.randrange(1, 1000000), 1000000))
        if low < fraction(v) < high and v not in points:
            points.append(v)
    if len(points) != 8:
        raise ValueError('unable to select eight distinct values at output precision')
    seen = [*points, *examples]
    held = []
    for _ in range(100000):
        v = number(low + (high - low) * Fraction(rng.randrange(1, 1000000), 1000000))
        if low < fraction(v) < high and v not in held and allowed(v, seen):
            held.append(v)
            if len(held) == 2:
                break
    if len(held) != 2:
        raise ValueError('unable to select independent values')
    epsilon = (high - low) / 1000000
    invalid = [number(low - epsilon), number(high + epsilon)]
    if not fraction(invalid[0]) < low or not fraction(invalid[1]) > high:
        raise ValueError('outside-bound precision exhausted')
    return points, held, invalid


def integer_proposals(scope, control, examples, seed):
    low, high = control['min'], control['max']
    if high - low < 9:
        raise ValueError('not enough distinct integers')
    rng = random.Random(int.from_bytes(hashlib.sha256(f'{seed}:{scope}'.encode()).digest(), 'big'))
    for _ in range(5000):
        points = [low, high, *rng.sample(range(low + 1, high), 6)]
        seen = set(points + examples)
        excluded = seen | {2 * a - b for a in seen for b in seen if a != b}
        excluded |= {(a + b) // 2 for a in seen for b in seen if a != b and (a + b) % 2 == 0}
        if high - low <= 20000:
            candidates = [n for n in range(low, high + 1) if n not in excluded]
            if len(candidates) >= 2:
                return points, rng.sample(candidates, 2), [low - 1, high + 1]
        else:
            held = set()
            for _ in range(100):
                candidate = rng.randrange(low, high + 1)
                if candidate not in excluded:
                    held.add(candidate)
                if len(held) == 2:
                    return points, sorted(held), [low - 1, high + 1]
    raise ValueError('no independent integer selection found')


def generate(seed, revision):
    inputs = {}
    all_entries = []
    for path in sorted((ROOT / 'Drafts').glob('*.draft.json')):
        raw = path.read_bytes()
        repo_path = path.relative_to(REPO).as_posix()
        source = subprocess.run(['git', 'show', f'{revision}:{repo_path}'], cwd=REPO, check=True, stdout=subprocess.PIPE).stdout
        if source != raw:
            raise ValueError(f'draft differs from source revision: {repo_path}')
        inputs[path.name] = hashlib.sha256(raw).hexdigest()
        family = json.loads(raw)
        all_entries.extend((name, entry, family['_meta']['family'], path.name) for name, entry in sorted(family.items()) if name != '_meta')
    audit = build_report(revision, 8)
    blocked = {item['scope']: item for item in audit['blocked']}
    variations, heldout, invalid, unparsed = {}, {}, {}, {}
    status = {}
    counts = {}
    for scope, entry, family, filename in all_entries:
        counts.setdefault(family, {'total': 0, 'provisional': 0, 'blocked': 0, 'unresolved': 0})
        counts[family]['total'] += 1
        controls = entry['controls']
        if scope not in blocked and len(controls) == 1:
            c = controls[0]
            lo, hi = c.get('min'), c.get('max')
            if c.get('unit', '').lower() in INTEGER_UNITS and type(lo) is int and type(hi) is int and hi - lo + 1 < 10:
                blocked[scope] = {'scope': scope, 'draft': f'Drafts/{filename}', 'pointer': '/' + scope.replace('~', '~0').replace('/', '~1'), 'reasons': ['fewer than ten values in the integer domain for eight distinct variations and two disjoint held-out cases'], 'proof': {'control': c['name'], 'unit': c['unit'], 'minimum': lo, 'maximum': hi, 'domain_size': hi - lo + 1, 'required_distinct_values': 10}}
        if scope in blocked:
            state = 'blocked'
        elif len(controls) != 1:
            state = 'unresolved'
        else:
            c = controls[0]
            lo, hi = c.get('min'), c.get('max')
            examples = [item.get('values', {}).get(c.get('name')) for item in entry['examples']]
            integer = c.get('unit', '').lower() in INTEGER_UNITS or 'integer' in c.get('notes', '').lower()
            numeric = all(type(x) in (int, float) for x in [lo, hi, *examples])
            if not numeric or (not integer and c.get('unit') not in REAL_UNITS) or (integer and any(type(x) is not int for x in [lo, hi, *examples])):
                state = 'unresolved'
            else:
                try:
                    choose = integer_proposals if integer else proposals
                    points, reserved, outside = choose(scope, c, examples, seed)
                except ValueError:
                    state = 'unresolved'
                else:
                    state = 'provisional'
                    name = c['name']
                    kind = 'integer' if integer else 'real'
                    variations[scope] = {'unit': c['unit'], 'control': name, 'numeric_kind': kind, 'bounds': [lo, hi], 'cases': [{name: v} for v in points]}
                    payload = {'unit': c['unit'], 'control': name, 'numeric_kind': kind, 'cases': [{name: v} for v in reserved]}
                    heldout[scope] = {**payload, 'sha256': digest(payload)}
                    invalid[scope] = {'unit': c['unit'], 'control': name, 'numeric_kind': kind, 'cases': [{'bound': side, 'values': {name: v}} for side, v in zip(('below_minimum', 'above_maximum'), outside)]}
        status[scope] = state
        counts[family][state] += 1
        unparsed[scope] = {'status': state, 'setup': entry['setup'], 'control_notes': {c['name']: c.get('notes', '') for c in controls}, 'unresolved_questions': entry.get('unresolved_questions', []), 'limitation': 'Prose constraints, applicability, discrete domains and native legality are not evaluated.'}
    metadata = {'schema': 'kit-offline-draft-cases/partial-1', 'source_revision': revision, 'seed': seed, 'input_sha256': inputs, 'family_counts': counts}
    return {
        'Variations.json': {**metadata, 'scopes': variations},
        'HeldOut.json': {**metadata, 'scopes': heldout, 'sha256': digest({**metadata, 'scopes': heldout})},
        'Invalid.json': {**metadata, 'scopes': invalid},
        'Unparsed.json': {**metadata, 'scopes': unparsed},
        'Blocked.json': {**metadata, 'scopes': dict(sorted(blocked.items()))},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=SEED)
    parser.add_argument('--source-revision', default=REVISION)
    parser.add_argument('--output-dir', type=Path, default=HERE)
    args = parser.parse_args()
    if not re.fullmatch(r'[0-9a-f]{40}', args.source_revision):
        parser.error('source revision must be a full lowercase Git SHA')
    outputs = generate(args.seed, args.source_revision)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in outputs.items():
        (args.output_dir / name).write_text(json.dumps(content, indent=2, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({name: hashlib.sha256((args.output_dir / name).read_bytes()).hexdigest() for name in outputs}, indent=2))


if __name__ == '__main__':
    main()
