# SPDX-License-Identifier: MIT
"""Check the generated portion without treating unresolved scopes as complete."""
import argparse
import hashlib
import itertools
import json
import math
from collections import Counter
from fractions import Fraction
from pathlib import Path
import ConstraintCases
from CheckFeasibility import build_report

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def q(value):
    return Fraction(str(value))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(directory, constraints_dir=HERE / 'Constraints'):
    names = ['Variations', 'HeldOut', 'Invalid', 'Unparsed', 'Blocked']
    outputs = {name: json.loads((directory / f'{name}.json').read_text(encoding='utf-8')) for name in names}
    v, h, bad, u, blocked = (outputs[name] for name in names)
    keys = ('schema', 'source_revision', 'seed', 'input_sha256', 'family_counts')
    require(all(all(outputs[name][key] == v[key] for key in keys) for name in names), 'metadata mismatch')
    require(digest({key: value for key, value in h.items() if key != 'sha256'}) == h['sha256'], 'top-level held-out seal mismatch')
    entries, families = {}, {}
    for path in sorted((ROOT / 'Drafts').glob('*.draft.json')):
        raw = path.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == v['input_sha256'].get(path.name), f'input hash mismatch: {path.name}')
        family = json.loads(raw)
        for scope, entry in family.items():
            if scope != '_meta':
                require(scope not in entries, f'duplicate scope: {scope}')
                entries[scope] = entry
                families[scope] = 'family:' + family['_meta']['family'].removeprefix('family:')
    constraints, hashes = ConstraintCases.load(constraints_dir, {scope: (entry, families[scope]) for scope, entry in entries.items()})
    require(all(v['input_sha256'].get(name) == value for name, value in hashes.items()), 'constraint input hash mismatch')
    require(set(v['input_sha256']) == {path.name for path in (ROOT / 'Drafts').glob('*.draft.json')} | set(hashes), 'input inventory mismatch')
    require(set(u['scopes']) == set(entries), 'scope inventory mismatch')
    statuses = {scope: item['status'] for scope, item in u['scopes'].items()}
    require(set(statuses.values()) <= {'blocked', 'provisional', 'unresolved'}, 'invalid scope status')
    family_counts = {}
    for scope, status in statuses.items():
        counts = family_counts.setdefault(families[scope], {'total': 0, 'provisional': 0, 'blocked': 0, 'unresolved': 0})
        counts['total'] += 1
        counts[status] += 1
    require(family_counts == v['family_counts'], 'family counts mismatch')
    selected = {s for s, status in statuses.items() if status == 'provisional'}
    require(selected == set(v['scopes']) == set(h['scopes']) == set(bad['scopes']), 'partial case inventory mismatch')
    require({s for s, status in statuses.items() if status == 'blocked'} == set(blocked['scopes']), 'blocked inventory mismatch')
    fallback_proofs = {item['scope']: item for item in build_report(v['source_revision'], 0)['blocked']}
    for scope in blocked['scopes']:
        if scope in constraints:
            spec, trees = constraints[scope]
            proof = ConstraintCases.integer_block(spec, entries[scope]['examples'], trees) or ConstraintCases.discrete_block(spec, trees)
            require(proof is not None and blocked['scopes'][scope] == {'scope': scope, 'proof': proof}, f'{scope}: invalid blocked proof')
        else:
            require(blocked['scopes'][scope] == fallback_proofs.get(scope), f'{scope}: invalid fallback blocked proof')
    for scope in sorted(selected):
        entry = entries[scope]
        if scope in constraints:
            spec, trees = constraints[scope]
            variations, holdout, invalid = v['scopes'][scope], h['scopes'][scope], bad['scopes'][scope]
            require(digest({key: value for key, value in holdout.items() if key != 'sha256'}) == holdout['sha256'], f'{scope}: seal mismatch')
            require(variations['controls'] == spec['controls'] and variations['variation_controls'] == spec['variation_controls'] and variations['fixed'] == spec.get('fixed', {}), f'{scope}: constraint metadata mismatch')
            points, reserved = variations['cases'], holdout['cases']
            controls, varied = spec['controls'], spec['variation_controls']
            examples = [case['values'] for case in entry['examples']]
            require(all(set(point) == set(controls) for point in points + reserved), f'{scope}: control set mismatch')
            require(all(point[name] == spec['base'][name] for point in points + reserved for name in controls if name not in varied), f'{scope}: fixed control changed')
            require(len({canonical(point) for point in points}) == len(points) and len({canonical(point) for point in reserved}) == len(reserved), f'{scope}: duplicate points')
            require(all(all(ConstraintCases.valid_value(control, point[name]) for name, control in controls.items()) and all(ConstraintCases.evaluate(tree, point) for tree in trees) for point in points + reserved), f'{scope}: invalid valid-case point')
            numeric = [name for name in varied if controls[name]['type'] in ('integer', 'real')]
            discrete = [name for name in varied if controls[name]['type'] in ('enum', 'boolean')]
            require(all(name in numeric for name, control in controls.items() if control['type'] in ('integer', 'real')), f'{scope}: fixed numeric coordinate cannot be independent')
            require(spec['base'] in points, f'{scope}: base case missing')
            if len(numeric) > 1:
                for values in itertools.product(*([controls[name]['min'], controls[name]['max']] for name in numeric)):
                    corner = {**spec['base'], **dict(zip(numeric, values))}
                    if all(ConstraintCases.evaluate(tree, corner) for tree in trees):
                        if corner not in points:
                            require(any(q(point[name]) in ConstraintCases.excluded_values([p[name] for p in points + examples + [corner] if name in p]) for point in reserved for name in numeric), f'{scope}: valid corner omitted without independence conflict')
            for name in varied:
                sweep = [point for point in points if all(point[other] == spec['base'][other] for other in controls if other != name)]
                require(len({canonical(point[name]) for point in sweep}) == variations['variation_counts'][name], f'{scope}: variation count mismatch for {name}')
            for name in discrete:
                values = controls[name].get('values', [False, True])
                require(all(any(point[name] == value for point in points) for value in values), f'{scope}: discrete coverage missing for {name}')
            for point in reserved:
                require(point not in points and not any(all(name in example and example[name] == point[name] for name in controls) for example in examples), f'{scope}: held-out point already seen')
                for name in numeric:
                    seen = {q(p[name]) for p in points + examples if name in p and type(p[name]) in (int, float)}
                    candidate = q(point[name])
                    require(candidate not in seen and all(candidate != (a+b)/2 and candidate != 2*a-b for a in seen for b in seen if a != b), f'{scope}: held-out numeric coordinate is not independent: {name}')
            require(len(reserved) >= 2, f'{scope}: insufficient held-out cases')
            if discrete:
                domains = [controls[name].get('values', [False, True]) for name in discrete]
                seen = {tuple(point[name] for name in discrete) for point in points + examples if all(name in point and point[name] in values for name, values in zip(discrete, domains))}
                if holdout['enum-limited']:
                    feasible = ConstraintCases.feasible_discrete(spec, trees, discrete, domains)
                    require(feasible and set(feasible) <= seen, f'{scope}: enum-limited is not established')
                else:
                    require(all(tuple(point[name] for name in discrete) not in seen for point in reserved), f'{scope}: held-out enum combination already seen')
            for name, control in controls.items():
                if control['type'] in ('enum', 'boolean', 'text'):
                    matches = [item for item in invalid['cases'] if item['rule'] == f'{name} outside_domain']
                    require(len(matches) == 1, f'{scope}: invalid domain case missing: {name}')
                    point = matches[0]['values']
                    require(set(point) == set(controls) and not ConstraintCases.valid_value(control, point[name]) and all(ConstraintCases.valid_value(other, point[key]) for key, other in controls.items() if key != name), f'{scope}: invalid domain case changes other domains')
                    continue
                if control['type'] not in ('integer', 'real'):
                    continue
                for side, compare in (('below_minimum', lambda value: value < control['min']), ('above_maximum', lambda value: value > control['max'])):
                    matches = [item for item in invalid['cases'] if item['rule'] == f'{name} {side}']
                    require(len(matches) == 1 and compare(matches[0]['values'][name]), f'{scope}: invalid bound case missing: {name} {side}')
                    point = matches[0]['values']
                    require(set(point) == set(controls) and all(ConstraintCases.valid_value(other, point[key]) for key, other in controls.items() if key != name), f'{scope}: invalid bound case changes other domains')
                    if control['type'] == 'integer':
                        require(type(point[name]) is int and point[name] == control['min' if side == 'below_minimum' else 'max'] + (-1 if side == 'below_minimum' else 1), f'{scope}: integer invalid value is not adjacent')
            for index, rule in enumerate(spec['constraints']):
                matches = [item for item in invalid['cases'] if item['rule'] == rule['expr'] and item.get('source') == rule['source']]
                if len(matches) == 1 and 'proof' in matches[0]:
                    proof = ConstraintCases.domain_entailment(trees[index], controls) or ConstraintCases.equivalent_rule(index, trees) or ConstraintCases.stronger_rule(index, trees)
                    require(proof is not None and matches[0]['proof'] == proof, f'{scope}: invalid entailment proof: {rule["expr"]}')
                    continue
                require(len(matches) == 1 and not ConstraintCases.evaluate(trees[index], matches[0]['values']) and all(ConstraintCases.evaluate(tree, matches[0]['values']) for j, tree in enumerate(trees) if j != index), f'{scope}: constraint violation missing: {rule["expr"]}')
                point = matches[0]['values']
                require(set(point) == set(controls) and all(ConstraintCases.valid_value(control, point[name]) for name, control in controls.items()), f'{scope}: constraint violation outside a control domain')
            continue
        controls = entry['controls']
        require(len(controls) == 1, f'{scope}: expected one control')
        control = controls[0]
        name, unit = control['name'], control['unit']
        variations, holdout, invalid = v['scopes'][scope], h['scopes'][scope], bad['scopes'][scope]
        require(all(item['control'] == name and item['unit'] == unit for item in (variations, holdout, invalid)), f'{scope}: control or unit mismatch')
        kind = variations['numeric_kind']
        require(kind in ('integer', 'real') and all(item['numeric_kind'] == kind for item in (holdout, invalid)), f'{scope}: numeric kind mismatch')
        require(variations['bounds'] == [control['min'], control['max']], f'{scope}: bounds mismatch')
        require(digest({key: value for key, value in holdout.items() if key != 'sha256'}) == holdout['sha256'], f'{scope}: seal mismatch')
        expected_count = min(8, control['max'] - control['min'] - 1) if kind == 'integer' else 8
        require(len(variations['cases']) == expected_count == variations['variation_count'] and len(holdout['cases']) >= 2, f'{scope}: incorrect case count')
        require(all(set(case) == {name} for case in variations['cases'] + holdout['cases']), f'{scope}: invalid control set')
        values = [q(case[name]) for case in variations['cases']]
        reserved = [q(case[name]) for case in holdout['cases']]
        examples = [q(case['values'][name]) for case in entry['examples']]
        low, high = q(control['min']), q(control['max'])
        require(len(set(values)) == expected_count and (expected_count < 8 or (low in values and high in values)), f'{scope}: variation coverage mismatch')
        require(len(set(reserved)) == len(reserved), f'{scope}: duplicate held-out value')
        require(all(low <= n <= high for n in values + reserved), f'{scope}: out-of-bounds case')
        seen = set(values + examples)
        for candidate in reserved:
            require(candidate not in seen, f'{scope}: held-out value already seen')
            require(all(candidate != (a+b)/2 and candidate != 2*a-b for a in seen for b in seen if a != b), f'{scope}: held-out midpoint or one-step extrapolation')
        outside = invalid['cases']
        require(len(outside) == 2 and [x['bound'] for x in outside] == ['below_minimum', 'above_maximum'], f'{scope}: invalid-bound inventory')
        require(all(item['rule'] == f'{name} {item["bound"]}' for item in outside), f'{scope}: invalid-bound rule mismatch')
        require(all(set(x['values']) == {name} for x in outside), f'{scope}: invalid controls')
        if kind == 'integer':
            require(all(type(case[name]) is int for case in variations['cases'] + holdout['cases'] + [x['values'] for x in outside]), f'{scope}: fractional integer')
            require(outside[0]['values'][name] == control['min'] - 1 and outside[1]['values'][name] == control['max'] + 1, f'{scope}: integer invalid values not adjacent')
        require(q(outside[0]['values'][name]) < low and q(outside[1]['values'][name]) > high, f'{scope}: invalid case within bound')
    return Counter(statuses.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=HERE)
    parser.add_argument('--constraints-dir', type=Path, default=HERE / 'Constraints')
    parser.add_argument('--allow-partial', action='store_true', help='check the provisional subset without claiming corpus completion')
    args = parser.parse_args()
    counts = check(args.input_dir, args.constraints_dir)
    print(json.dumps(dict(sorted(counts.items())), sort_keys=True))
    if counts['unresolved'] and not args.allow_partial:
        raise SystemExit('incomplete: unresolved scopes remain; use --allow-partial to check only generated proposals')


if __name__ == '__main__':
    main()
