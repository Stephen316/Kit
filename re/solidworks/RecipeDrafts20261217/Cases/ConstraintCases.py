# SPDX-License-Identifier: MIT
"""Parse and evaluate the restricted recipe constraint language."""
import hashlib
import itertools
import json
import math
import operator
import random
import re
from fractions import Fraction

def valid_value(control, value):
    kind = control['type']
    if kind in ('real', 'integer'):
        return type(value) in ((int,) if kind == 'integer' else (int, float)) and control['min'] <= value <= control['max']
    if kind == 'boolean':
        return type(value) is bool
    if kind == 'enum':
        return type(value) in (str, int, float) and value in control['values']
    return type(value) is str


def parse(expr, controls):
    names = '|'.join(re.escape(name) for name in sorted(controls, key=lambda name: (-len(name), name)))
    token_pattern = re.compile(r'\s*(?:(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?)|(' + names + r')(?![A-Za-z_0-9])|([A-Za-z_][A-Za-z_0-9]*)|("(?:[^"\\]|\\["\\/bfnrt]|\\u[0-9a-fA-F]{4})*")|(<=|>=|==|!=|[<>+*\-]))')
    tokens, pos = [], 0
    while pos < len(expr):
        match = token_pattern.match(expr, pos)
        if not match:
            if expr[pos:].isspace():
                break
            raise ValueError(f'unexpected token at offset {pos}')
        tokens.append(next(group for group in match.groups() if group is not None))
        pos = match.end()
    index = 0

    def comparison():
        nonlocal index

        def linear():
            nonlocal index
            terms, sign = [], 1
            if index < len(tokens) and tokens[index] in ('+', '-'):
                sign = -1 if tokens[index] == '-' else 1
                index += 1
            while True:
                if index >= len(tokens):
                    raise ValueError('expected numeric term')
                token = tokens[index]
                index += 1
                if re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', token):
                    coefficient = Fraction(token) * sign
                    name = None
                    if index < len(tokens) and tokens[index] == '*':
                        index += 1
                        if index >= len(tokens) or tokens[index] not in controls or controls[tokens[index]]['type'] not in ('integer', 'real'):
                            raise ValueError('expected numeric control after multiplier')
                        name = tokens[index]
                        index += 1
                    terms.append((coefficient, name))
                elif token in controls and controls[token]['type'] in ('integer', 'real'):
                    terms.append((Fraction(sign), token))
                else:
                    raise ValueError(f'invalid numeric term {token!r}')
                if index >= len(tokens) or tokens[index] not in ('+', '-'):
                    return terms
                sign = -1 if tokens[index] == '-' else 1
                index += 1

        if index < len(tokens) and tokens[index] in controls and controls[tokens[index]]['type'] in ('enum', 'boolean'):
            name = tokens[index]
            index += 1
            operators = ('==', '!=') if controls[name]['type'] == 'enum' else ('==',)
            if index >= len(tokens) or tokens[index] not in operators:
                raise ValueError('invalid enum or boolean operator')
            operator = tokens[index]
            index += 1
            if index >= len(tokens):
                raise ValueError('missing literal')
            literal = tokens[index]
            index += 1
            if controls[name]['type'] == 'enum' and literal.startswith('"'):
                value = json.loads(literal)
            elif controls[name]['type'] == 'boolean' and literal in ('true', 'false'):
                value = literal == 'true'
            else:
                raise ValueError('invalid literal')
            return ('test', name, operator, value)
        left = linear()
        if index >= len(tokens) or tokens[index] not in ('<', '<=', '>', '>=', '==', '!='):
            raise ValueError('expected comparison operator')
        operator = tokens[index]
        index += 1
        return ('numeric', left, operator, linear())

    if tokens and tokens[0] == 'if':
        index = 1
        antecedent = comparison()
        if index >= len(tokens) or tokens[index] != 'then':
            raise ValueError('expected then')
        index += 1
        tree = ('if', antecedent, comparison())
    else:
        tree = comparison()
    if index != len(tokens):
        raise ValueError(f'unexpected token {tokens[index]!r}')
    return tree


def evaluate(tree, point):
    if tree[0] == 'if':
        return not evaluate(tree[1], point) or evaluate(tree[2], point)
    if tree[0] == 'test':
        left, right = point[tree[1]], tree[3]
    else:
        def total(terms):
            return sum((coefficient * (Fraction(str(point[name])) if name else 1) for coefficient, name in terms), Fraction())
        left, right = total(tree[1]), total(tree[3])
    return {'<': operator.lt, '<=': operator.le, '>': operator.gt,
            '>=': operator.ge, '==': operator.eq, '!=': operator.ne}[tree[2]](left, right)


def load(directory, entries):
    result, hashes = {}, {}
    if not directory.exists():
        return result, hashes
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate key {key!r}')
            result[key] = value
        return result
    for path in sorted(directory.glob('*.json')):
        raw = path.read_bytes()
        try:
            data = json.loads(raw, object_pairs_hook=unique_pairs, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f'invalid number {value}')))
        except (ValueError, UnicodeDecodeError) as error:
            raise ValueError(f'{path}: invalid JSON: {error}') from error
        family = data['_meta']['family']
        if path.stem != family.removeprefix('family:'):
            raise ValueError(f'{path}: family does not match filename')
        hashes['Constraints/' + path.name] = hashlib.sha256(raw).hexdigest()
        for scope, spec in data.items():
            if scope == '_meta':
                continue
            if scope not in entries or entries[scope][1] != family:
                raise ValueError(f'{path}: {scope}: unknown scope or family')
            try:
                controls, base = spec['controls'], spec['base']
                if set(controls) != set(base) or not controls:
                    raise ValueError('base must specify every control')
                if set(controls) != {control['name'] for control in entries[scope][0]['controls']}:
                    raise ValueError('controls do not match draft')
                if len(spec['variation_controls']) != len(set(spec['variation_controls'])):
                    raise ValueError('duplicate variation control')
                for name, control in controls.items():
                    if not name or name != name.strip() or name in ('if', 'then', 'true', 'false'):
                        raise ValueError(f'invalid control name {name!r}')
                    kind, value = control['type'], base[name]
                    if kind in ('integer', 'real'):
                        lo, hi = control['min'], control['max']
                        types = (int,) if kind == 'integer' else (int, float)
                        if any(type(item) not in types or not math.isfinite(item) for item in (lo, hi, value)) or not lo <= value <= hi:
                            raise ValueError(f'invalid numeric bounds or base for {name}')
                    elif kind in ('enum', 'text'):
                        values = control['values' if kind == 'enum' else 'examples']
                        types = (str, int, float) if kind == 'enum' else (str,)
                        if not values or any(type(v) not in types or (type(v) in (int, float) and not math.isfinite(v)) for v in values) or len(values) != len(set(values)) or type(value) not in types or (kind == 'enum' and value not in values):
                            raise ValueError(f'invalid domain or base for {name}')
                    elif kind != 'boolean' or type(value) is not bool:
                        raise ValueError(f'invalid type or base for {name}')
                if any(name not in controls or controls[name]['type'] == 'text' for name in spec['variation_controls']):
                    raise ValueError('invalid variation control')
                trees = []
                for rule in spec['constraints']:
                    expr = rule['expr']
                    try:
                        trees.append(parse(expr, controls))
                    except (ValueError, TypeError) as error:
                        raise ValueError(f'expr {expr!r}: {error}') from error
                    if not rule['source'].startswith('/'):
                        raise ValueError(f'expr {expr!r}: invalid source pointer')
                if not all(evaluate(tree, base) for tree in trees):
                    raise ValueError('base violates constraint')
                result[scope] = (spec, trees)
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError(f'{path}: {scope}: {error}') from error
    return result, hashes


def domain(control, rng):
    kind = control['type']
    if kind == 'enum':
        return list(control['values'])
    if kind == 'boolean':
        return [False, True]
    lo, hi = control['min'], control['max']
    if kind == 'integer':
        if hi - lo <= 500:
            values = list(range(lo, hi + 1))
            rng.shuffle(values)
            return list(dict.fromkeys([lo, hi] + values))
        return [lo, hi] + [rng.randint(lo, hi) for _ in range(300)]
    return [lo, hi] + [round(lo + (hi - lo) * rng.randrange(1, 1000000) / 1000000, 10) for _ in range(300)]


def generate(scope, spec, trees, examples, seed):
    controls, base, varied = spec['controls'], spec['base'], spec['variation_controls']
    rng = random.Random(int.from_bytes(hashlib.sha256(f'{seed}:{scope}'.encode()).digest(), 'big'))
    domains = {name: domain(controls[name], rng) for name in varied}
    numeric = [name for name in varied if controls[name]['type'] in ('integer', 'real')]
    discrete = [name for name in varied if controls[name]['type'] in ('enum', 'boolean')]
    if any(control['type'] in ('integer', 'real') and name not in numeric for name, control in controls.items()):
        raise ValueError('a fixed numeric coordinate cannot be independent of the base')
    valid = lambda point: all(evaluate(tree, point) for tree in trees)
    examples = [case.get('values', {}) for case in examples]
    variations = [dict(base)]
    counts = {}
    for name in varied:
        values = domains[name]
        if controls[name]['type'] == 'integer':
            target = min(8, controls[name]['max'] - controls[name]['min'] - 1)
        elif name in numeric:
            target = 8
        else:
            target = len(values)
        for value in values:
            point = {**base, name: value}
            if point not in variations and valid(point) and sum(p[name] != base[name] for p in variations) < target - 1:
                variations.append(point)
        counts[name] = len({p[name] for p in variations})
        if name in numeric and target > 1 and counts[name] < 2:
            raise ValueError(f'no valid one-control sweep found for {name}')
    for name in discrete:
        for value in domains[name]:
            if any(point[name] == value for point in variations):
                continue
            for _ in range(5000):
                point = {**base, **{other: rng.choice(values) for other, values in domains.items()}, name: value}
                if valid(point):
                    variations.append(point)
                    break
            else:
                raise ValueError(f'cannot cover value {value!r} for {name}')
    corners = [[controls[name]['min'], controls[name]['max']] for name in numeric]
    for values in itertools.product(*corners) if len(numeric) > 1 else ():
        point = {**base, **dict(zip(numeric, values))}
        if point not in variations and valid(point):
            variations.append(point)
    for name in varied:
        counts[name] = len({p[name] for p in variations if all(p[other] == base[other] for other in controls if other != name)})
    combos = list(itertools.product(*(domains[name] for name in discrete))) if discrete and math.prod(len(domains[name]) for name in discrete) <= 4096 else []
    seen_combos = {tuple(p[name] for name in discrete) for p in variations + examples if all(name in p for name in discrete)}
    unseen = [combo for combo in combos if combo not in seen_combos]
    enum_limited = bool(discrete and combos and not unseen)
    excluded = {}
    for name in numeric:
        seen = {Fraction(str(p[name])) for p in variations + examples if name in p and type(p[name]) in (int, float)}
        excluded[name] = seen | {(a + b) / 2 for a in seen for b in seen if a != b} | {2 * a - b for a in seen for b in seen if a != b}
    held = []
    for _ in range(0 if enum_limited and not numeric else 10000):
        point = dict(base)
        for name in numeric:
            point[name] = rng.choice(domains[name])
        if discrete:
            combo = rng.choice(unseen or combos) if combos else tuple(rng.choice(domains[name]) for name in discrete)
            if not combos and combo in seen_combos:
                continue
            point.update(zip(discrete, combo))
        if point in variations or any(all(name in example and example[name] == point[name] for name in controls) for example in examples) or point in held or not valid(point):
            continue
        if all(Fraction(str(point[name])) not in excluded[name] for name in numeric):
            held.append(point)
            if len(held) == 2:
                break
    if len(held) < 2 and not (enum_limited and not numeric):
        raise ValueError('bounded search found fewer than two independent held-out points')
    invalid = []
    for name, control in controls.items():
        if control['type'] not in ('real', 'integer'):
            continue
        lo, hi = control['min'], control['max']
        step = 1 if control['type'] == 'integer' else max((hi - lo) / 1000000, 1e-9)
        for side, value in (('below_minimum', lo - step), ('above_maximum', hi + step)):
            if control['type'] == 'real':
                if side == 'below_minimum' and not value < lo:
                    value = math.nextafter(lo, -math.inf)
                if side == 'above_maximum' and not value > hi:
                    value = math.nextafter(hi, math.inf)
                if not math.isfinite(value):
                    raise ValueError(f'outside-bound precision exhausted for {name}')
            invalid.append({'rule': f'{name} {side}', 'values': {**base, name: value}})
    invalid_domains = {name: domains[name] if name in domains else domain(control, rng) for name, control in controls.items() if control['type'] != 'text'}
    for index, tree in enumerate(trees):
        found = None
        for name in invalid_domains:
            for value in invalid_domains[name]:
                point = {**base, name: value}
                if not evaluate(tree, point) and all(evaluate(other, point) for j, other in enumerate(trees) if j != index):
                    found = point
                    break
            if found is not None:
                break
        if found is None:
            for _ in range(10000):
                point = {**base, **{name: rng.choice(values) for name, values in invalid_domains.items()}}
                if not evaluate(tree, point) and all(evaluate(other, point) for j, other in enumerate(trees) if j != index):
                    found = point
                    break
        if found is None:
            raise ValueError(f'no isolated violation found for constraint {spec["constraints"][index]["expr"]!r}')
        invalid.append({'rule': spec['constraints'][index]['expr'], 'source': spec['constraints'][index]['source'], 'values': found})
    return variations, held, invalid, counts, enum_limited
