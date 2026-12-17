#!/usr/bin/env python3
import argparse
import ast
import json
import math
import operator
import sys
from pathlib import Path

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
COMPARISONS = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
               ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
FUNCTIONS = {'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'radians': math.radians}


def finite(value, path):
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f'{path}: non-finite number')
    if isinstance(value, list):
        for i, item in enumerate(value): finite(item, f'{path}[{i}]')
    if isinstance(value, dict):
        for key, item in value.items(): finite(item, f'{path}.{key}')


def load(path):
    def no_constant(value): raise ValueError(f'non-finite number {value}')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise ValueError(f'duplicate JSON key: {key}')
            result[key] = value
        return result
    result = json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=no_constant, object_pairs_hook=unique)
    finite(result, str(path))
    return result


def expression(text, controls):
    def visit(node):
        if isinstance(node, ast.Expression): return visit(node.body)
        if isinstance(node, ast.List): return [visit(item) for item in node.elts]
        if isinstance(node, ast.Constant) and type(node.value) in (int, float, str, bool): return node.value
        if isinstance(node, ast.Name):
            if node.id not in controls: raise ValueError(f'missing control value: {node.id}')
            value = controls[node.id]
            if type(value) not in (int, float, str, bool): raise ValueError(f'control {node.id} must be scalar')
            return value
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = visit(node.left), visit(node.right)
            if type(left) not in (int, float) or type(right) not in (int, float): raise ValueError('arithmetic requires numbers')
            return OPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            if type(value) not in (int, float): raise ValueError('unary sign requires a number')
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in COMPARISONS:
            return COMPARISONS[type(node.ops[0])](visit(node.left), visit(node.comparators[0]))
        if isinstance(node, ast.IfExp):
            condition = visit(node.test)
            if type(condition) is not bool: raise ValueError('conditional expression requires a boolean condition')
            return visit(node.body if condition else node.orelse)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords:
            value = visit(node.args[0])
            if type(value) not in (int, float): raise ValueError(f'{node.func.id} requires a number')
            return FUNCTIONS[node.func.id](value)
        raise ValueError(f'unsupported expected expression: {type(node).__name__}')
    result = visit(ast.parse(text, mode='eval'))
    finite(result, 'expected expression result')
    return result


def numeric(actual, expected, tolerance, kind):
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected): raise ValueError('numeric vector length or type mismatch')
        results = [numeric(a, e, tolerance, kind) for a, e in zip(actual, expected)]
        return all(r[0] for r in results), [r[1] for r in results]
    if type(expected) not in (int, float) or type(actual) not in (int, float): raise ValueError('numeric comparison requires numbers')
    delta = actual - expected
    finite(delta, 'delta')
    if kind == 'relative': limit = tolerance * abs(expected)
    elif kind == 'absolute': limit = tolerance
    else:
        absolute = tolerance['absolute']
        relative = tolerance['relative'] * abs(expected)
        limit = max(absolute, relative) if kind == 'max' else absolute + relative
    finite(limit, 'comparison limit')
    return abs(delta) <= limit, delta


def compare(definition, observation, controls, references):
    unit = observation.get('unit')
    if not isinstance(unit, str) or not unit: raise ValueError(f"{definition['observation_id']}: missing unit")
    if unit != definition['unit']: raise ValueError(f"{definition['observation_id']}: unit mismatch: expected {definition['unit']!r}, got {unit!r}")
    if 'value' not in observation: raise ValueError(f"{definition['observation_id']}: missing value")
    spec = definition['expected']
    if set(spec) == {'value'}: expected = spec['value']
    elif set(spec) == {'expression'}: expected = expression(spec['expression'], controls)
    elif set(spec) == {'reference'}:
        name = spec['reference']
        if name not in references: raise ValueError(f'missing reference observation: {name}')
        reference = references[name]
        if not isinstance(reference, dict) or reference.get('unit') != unit or 'value' not in reference:
            raise ValueError(f'{name}: reference must contain a value and matching unit {unit!r}')
        expected = reference['value']
    else: raise ValueError('expected must contain exactly one value, expression or reference')
    actual = observation['value']
    kind = definition['comparison']
    tolerance = definition['tolerance']
    if kind in ('max', 'combined'):
        if not isinstance(tolerance, dict) or set(tolerance) != {'absolute', 'relative'} or any(type(v) not in (int, float) or v < 0 for v in tolerance.values()):
            raise ValueError('combined tolerance requires non-negative absolute and relative numbers')
    elif type(tolerance) not in (int, float) or tolerance < 0: raise ValueError('tolerance must be a non-negative number')
    if kind in ('absolute', 'relative', 'max', 'combined'):
        passed, delta = numeric(actual, expected, tolerance, kind)
    elif kind in ('exact', 'ordered'):
        if kind == 'ordered' and (not isinstance(actual, list) or not isinstance(expected, list)): raise ValueError('ordered comparison requires arrays')
        passed = json.dumps(actual, sort_keys=True, ensure_ascii=False) == json.dumps(expected, sort_keys=True, ensure_ascii=False)
        delta = None
    elif kind == 'set':
        if not isinstance(actual, list) or not isinstance(expected, list): raise ValueError('set comparison requires arrays')
        canonical = lambda values: sorted({json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False) for x in values})
        passed = canonical(actual) == canonical(expected)
        delta = None
    else: raise ValueError(f'unknown comparison: {kind}')
    return {'observation_id': definition['observation_id'], 'quantity': definition['quantity'], 'phase': definition['phase'],
            'unit': unit, 'expected': expected, 'actual': actual, 'comparison': kind, 'tolerance': tolerance,
            'delta': delta, 'pass': passed}


def main():
    parser = argparse.ArgumentParser(description='Compare one phase of proposed, unverified measurements')
    parser.add_argument('definitions'); parser.add_argument('scope'); parser.add_argument('controls'); parser.add_argument('observations')
    parser.add_argument('--phase', required=True, choices=['saved', 'reopened', 'edited', 'recomputed', 'restored'])
    args = parser.parse_args()
    try:
        scopes = load(args.definitions)['scopes']
        if args.scope not in scopes: raise ValueError(f'unknown scope: {args.scope}')
        definitions = [d for d in scopes[args.scope] if d['phase'] == args.phase]
        if not definitions: raise ValueError(f'no executable definitions for {args.scope} phase {args.phase}')
        allowed = {'scope_id', 'observation_id', 'phase', 'quantity', 'unit', 'expected', 'comparison', 'tolerance', 'source', 'status', 'cases'}
        for definition in definitions:
            unknown = set(definition) - allowed
            if unknown: raise ValueError(f'unsupported definition fields: {sorted(unknown)}')
            if definition.get('scope_id') != args.scope: raise ValueError('definition scope_id mismatch')
        controls = load(args.controls)
        record = load(args.observations)
        if not isinstance(controls, dict) or not isinstance(record, dict): raise ValueError('controls and observation record must be JSON objects')
        if record.get('scope_id') != args.scope or record.get('phase') != args.phase: raise ValueError('observation scope_id or phase mismatch')
        if any('cases' in d for d in definitions):
            if not isinstance(record.get('case_id'), str) or not record['case_id']: raise ValueError('case_id is required for case-specific definitions')
            for d in definitions:
                if 'cases' in d and (not isinstance(d['cases'], list) or not d['cases'] or any(not isinstance(c, str) or not c for c in d['cases']) or len(set(d['cases'])) != len(d['cases'])):
                    raise ValueError('definition cases must be a non-empty array of case IDs')
            known_cases = {case for d in definitions for case in d.get('cases', [])}
            if record['case_id'] not in known_cases: raise ValueError(f'unknown case_id: {record["case_id"]}')
            definitions = [d for d in definitions if 'cases' not in d or record['case_id'] in d['cases']]
            if not definitions: raise ValueError(f'no executable definitions for case {record["case_id"]}')
        references = record.get('references', {})
        if not isinstance(references, dict): raise ValueError('references must be an object')
        items = record.get('observations')
        if not isinstance(items, list): raise ValueError('observations must be an array')
        if any(not isinstance(item, dict) or not isinstance(item.get('observation_id'), str) for item in items): raise ValueError('each observation requires an observation_id')
        by_id = {item['observation_id']: item for item in items}
        if len(by_id) != len(items): raise ValueError('duplicate observation_id')
        ids = [d['observation_id'] for d in definitions]
        if len(set(ids)) != len(ids): raise ValueError('duplicate definition observation_id')
        if set(ids) != set(by_id): raise ValueError(f'observation IDs mismatch: missing={sorted(set(ids)-set(by_id))}, unknown={sorted(set(by_id)-set(ids))}')
        results = [compare(d, by_id[d['observation_id']], controls, references) for d in definitions]
        success = all(r['pass'] for r in results)
        print(json.dumps({'scope_id': args.scope, 'phase': args.phase, 'status': 'pass' if success else 'fail',
                          'qualification': 'unverified; only extracted definitions were compared', 'measurements': results}, indent=2, allow_nan=False))
        return 0 if success else 1
    except (OSError, ValueError, TypeError, KeyError, SyntaxError, ArithmeticError, RecursionError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
