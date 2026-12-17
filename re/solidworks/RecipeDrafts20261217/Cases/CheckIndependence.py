# SPDX-License-Identifier: MIT
"""Check the generated portion without treating unresolved scopes as complete."""
import argparse
import hashlib
import json
from collections import Counter
from fractions import Fraction
from pathlib import Path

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


def check(directory):
    names = ['Variations', 'HeldOut', 'Invalid', 'Unparsed', 'Blocked']
    outputs = {name: json.loads((directory / f'{name}.json').read_text(encoding='utf-8')) for name in names}
    v, h, bad, u, blocked = (outputs[name] for name in names)
    keys = ('schema', 'source_revision', 'seed', 'input_sha256', 'family_counts')
    require(all(all(outputs[name][key] == v[key] for key in keys) for name in names), 'metadata mismatch')
    require(digest({key: value for key, value in h.items() if key != 'sha256'}) == h['sha256'], 'top-level held-out seal mismatch')
    entries = {}
    for path in sorted((ROOT / 'Drafts').glob('*.draft.json')):
        raw = path.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == v['input_sha256'].get(path.name), f'input hash mismatch: {path.name}')
        family = json.loads(raw)
        for scope, entry in family.items():
            if scope != '_meta':
                require(scope not in entries, f'duplicate scope: {scope}')
                entries[scope] = entry
    require(len(v['input_sha256']) == len(list((ROOT / 'Drafts').glob('*.draft.json'))), 'input inventory mismatch')
    require(set(u['scopes']) == set(entries), 'scope inventory mismatch')
    statuses = {scope: item['status'] for scope, item in u['scopes'].items()}
    require(set(statuses.values()) <= {'blocked', 'provisional', 'unresolved'}, 'invalid scope status')
    selected = {s for s, status in statuses.items() if status == 'provisional'}
    require(selected == set(v['scopes']) == set(h['scopes']) == set(bad['scopes']), 'partial case inventory mismatch')
    require({s for s, status in statuses.items() if status == 'blocked'} == set(blocked['scopes']), 'blocked inventory mismatch')
    for scope in sorted(selected):
        entry = entries[scope]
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
        require(len(variations['cases']) == 8 and len(holdout['cases']) >= 2, f'{scope}: incorrect case count')
        require(all(set(case) == {name} for case in variations['cases'] + holdout['cases']), f'{scope}: invalid control set')
        values = [q(case[name]) for case in variations['cases']]
        reserved = [q(case[name]) for case in holdout['cases']]
        examples = [q(case['values'][name]) for case in entry['examples']]
        low, high = q(control['min']), q(control['max'])
        require(len(set(values)) == 8 and low in values and high in values, f'{scope}: variation coverage mismatch')
        require(len(set(reserved)) == len(reserved), f'{scope}: duplicate held-out value')
        require(all(low <= n <= high for n in values + reserved), f'{scope}: out-of-bounds case')
        seen = set(values + examples)
        for candidate in reserved:
            require(candidate not in seen, f'{scope}: held-out value already seen')
            require(all(candidate != (a+b)/2 and candidate != 2*a-b for a in seen for b in seen if a != b), f'{scope}: held-out midpoint or one-step extrapolation')
        outside = invalid['cases']
        require(len(outside) == 2 and [x['bound'] for x in outside] == ['below_minimum', 'above_maximum'], f'{scope}: invalid-bound inventory')
        require(all(set(x['values']) == {name} for x in outside), f'{scope}: invalid controls')
        if kind == 'integer':
            require(all(type(case[name]) is int for case in variations['cases'] + holdout['cases'] + [x['values'] for x in outside]), f'{scope}: fractional integer')
            require(outside[0]['values'][name] == control['min'] - 1 and outside[1]['values'][name] == control['max'] + 1, f'{scope}: integer invalid values not adjacent')
        require(q(outside[0]['values'][name]) < low and q(outside[1]['values'][name]) > high, f'{scope}: invalid case within bound')
    return Counter(statuses.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=HERE)
    parser.add_argument('--allow-partial', action='store_true', help='check the provisional subset without claiming corpus completion')
    args = parser.parse_args()
    counts = check(args.input_dir)
    print(json.dumps(dict(sorted(counts.items())), sort_keys=True))
    if counts['unresolved'] and not args.allow_partial:
        raise SystemExit('incomplete: unresolved scopes remain; use --allow-partial to check only generated proposals')


if __name__ == '__main__':
    main()
