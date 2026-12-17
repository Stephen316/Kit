#!/usr/bin/env python3
"""Extract only mechanically unambiguous proposed checks; retain everything else as gaps."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
DRAFTS = HERE.parent / 'Drafts'
FIELDS = {'saved_observations': 'saved', 'reopened_observations': 'reopened',
          'driving_edit': 'edited', 'recompute': 'recomputed', 'restore': 'restored'}
VECTOR = re.compile(r'(moving face center|point) = \(([A-Za-z0-9_,+*/. -]+)\) (mm) within ([0-9.]+) mm per coordinate')
DIFFERENCE = re.compile(r'(Sheet-space annotation anchor or relevant endpoint difference against paired native control): mm, absolute tolerance ±([0-9.]+)')
COUNT = 'record solid body count (count, tolerance 0, expected 1)'


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def main():
    scopes = {}
    gaps = []
    for path in sorted(DRAFTS.glob('*.draft.json')):
        draft = json.loads(path.read_text(encoding='utf-8'))
        for scope, entry in sorted(draft.items()):
            if scope == '_meta':
                continue
            definitions = []
            scopes[scope] = definitions
            controls = {c['name'] for c in entry['controls']}
            for field, phase in FIELDS.items():
                for index, observation in enumerate(entry[field]):
                    pointer = '/' + scope.replace('~', '~0').replace('/', '~1') + '/' + field + '/' + str(index)
                    source = {'path': path.relative_to(ROOT).as_posix(), 'pointer': pointer}
                    found = []
                    m = VECTOR.search(observation)
                    if m:
                        parts = [part.strip() for part in m.group(2).split(',')]
                        if len(parts) == 3 and all(p == '0' or p in controls for p in parts):
                            found.append((m.group(1), 'mm', {'expression': '[' + ','.join(parts) + ']'}, float(m.group(4))))
                    m = DIFFERENCE.search(observation)
                    if m:
                        found.append((m.group(1), 'mm', {'value': 0}, float(m.group(2))))
                    if 'Zero missing nodes or references is required' in observation:
                        found.append(('missing_nodes_and_references', 'count', {'value': 0}, 0))
                    if 'with zero rebuild errors' in observation:
                        found.append(('rebuild_error_count', 'count', {'value': 0}, 0))
                    if COUNT in observation:
                        found.append(('body_count', 'count', {'value': 1}, 0))
                    for n, (quantity, unit, expected, tolerance) in enumerate(found):
                        definitions.append({'scope_id': scope, 'observation_id': field + '-' + str(index) + '-' + str(n),
                                            'phase': phase, 'quantity': quantity, 'unit': unit,
                                            'expected': expected, 'comparison': 'absolute', 'tolerance': tolerance,
                                            'source': source, 'status': 'unverified'})
                    reasons = []
                    if not found:
                        if not re.search(r'\b(measure|read|record|compare|count|volume|center|centre|position|distance|angle|error|diagnostic)\b', observation, re.I):
                            reasons.append('no identifiable measurement quantity')
                        if not re.search(r'toleran|within|±|\bexact\b', observation, re.I):
                            reasons.append('no explicit tolerance in this observation')
                        reasons.append('no unambiguous executable quantity, expectation, unit and tolerance pattern')
                    else:
                        reasons.append('other quantities in this narrative require manual interpretation')
                    gaps.append({'scope_id': scope, 'phase': phase, 'source': source, 'reasons': reasons})
            for index, item in enumerate(entry.get('measurement_definitions', [])):
                reasons = []
                if not item.get('quantity'): reasons.append('missing quantity')
                if item.get('tolerance') is None: reasons.append('missing tolerance')
                reasons.append('structured narrative does not independently bind an executable expected value to a lifecycle phase')
                gaps.append({'scope_id': scope, 'source': {'path': path.relative_to(ROOT).as_posix(),
                             'pointer': '/' + scope + '/measurement_definitions/' + str(index)}, 'reasons': reasons})
    for path in sorted((HERE.parent / 'Audits').glob('review-*.json')):
        review = json.loads(path.read_text(encoding='utf-8'))
        for scope, item in sorted(review.items()):
            if scope == '_meta' or not isinstance(item, dict):
                continue
            for index, definition in enumerate(item.get('measurement_definitions', [])):
                reasons = []
                if isinstance(definition, dict):
                    if not definition.get('quantity'): reasons.append('missing quantity')
                    if definition.get('tolerance') is None: reasons.append('missing tolerance')
                else:
                    reasons.append('free-text reviewer suggestion')
                reasons.append('review suggestions need reconciliation with revised draft expectations and lifecycle phase')
                gaps.append({'scope_id': scope, 'source': {'path': path.relative_to(ROOT).as_posix(),
                             'pointer': '/' + scope + '/measurement_definitions/' + str(index)}, 'reasons': reasons})
    write(HERE / 'Definitions.json', {'schema_version': 1, 'scopes': scopes})
    rows = [json.dumps(gap, ensure_ascii=False, allow_nan=False) for gap in gaps]
    (HERE / 'Gaps.json').write_text('{\n  "schema_version": 1,\n  "gaps": [\n    ' +
                                    ',\n    '.join(rows) + '\n  ]\n}\n', encoding='utf-8')
    total = sum(map(len, scopes.values()))
    covered = sum(bool(value) for value in scopes.values())
    print(f'scopes={len(scopes)} definitions={total} scopes_with_definitions={covered} gap_records={len(gaps)}')


if __name__ == '__main__':
    main()
