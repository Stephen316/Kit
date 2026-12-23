#!/usr/bin/env python3
"""Extract only mechanically unambiguous proposed checks; retain everything else as gaps."""
import hashlib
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


def resolve_pointer(document, pointer):
    value = document
    for token in pointer[1:].split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def text_digest(value):
    """Structured suggestions are hashed in their canonical JSON form, prose as it stands."""
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def given_phases():
    """Reviewed reasons for a scope and phase that has no check."""
    found = {}
    for path in sorted((HERE / 'Normalised').glob('*.json')):
        for item in json.loads(path.read_text(encoding='utf-8')).get('phase_dispositions', []):
            if (item['scope_id'], item['phase']) in found:
                raise ValueError(f'{path}: repeated phase disposition for {item["scope_id"]} {item["phase"]}')
            found[item['scope_id'], item['phase']] = item
    return found


def resolve_gaps(scopes, gaps):
    """Attach the reviewed answer for each passage. One answer covers every place in a family that repeats the passage."""
    answers, documents = {}, {}
    for path in sorted((HERE / 'Normalised').glob('*.json')):
        for item in json.loads(path.read_text(encoding='utf-8')).get('dispositions', []):
            key = (path.stem, item['text_sha256'])
            if key in answers:
                raise ValueError(f'{path}: repeated disposition {item["text_sha256"]}')
            answers[key] = item
    for gap in gaps:
        source = gap['source']
        if source['path'] not in documents:
            documents[source['path']] = json.loads((ROOT / source['path']).read_text(encoding='utf-8'))
        gap['text_sha256'] = text_digest(resolve_pointer(documents[source['path']], source['pointer']))
        answer = answers.get((gap['scope_id'].split(':')[1], gap['text_sha256']))
        if answer is None:
            continue
        gap['outcome'] = answer['outcome']
        if answer.get('reason'):
            gap['disposition'] = answer['reason']
        checks = [d['observation_id'] for d in scopes[gap['scope_id']] if d['source'] == source]
        checks += [name.split('#', 1)[1] for name in answer.get('covered_by', []) if name.split('#', 1)[0] == gap['scope_id']]
        if checks:
            gap['checks'] = sorted(set(checks))


def merge_normalised(scopes, gaps):
    for path in sorted((HERE / 'Normalised').glob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        draft_path = ROOT / data['draft']
        if draft_path.parent != DRAFTS or not draft_path.is_file():
            raise ValueError(f'{path}: invalid draft path')
        draft = json.loads(draft_path.read_text(encoding='utf-8'))
        for pointer, expected_digest in data['source_hashes'].items():
            value = resolve_pointer(draft, pointer)
            if not isinstance(value, str) or hashlib.sha256(value.encode('utf-8')).hexdigest() != expected_digest:
                raise ValueError(f'{path}: source changed at {pointer}; review normalisation')
        for definition in data['definitions']:
            scope = definition['scope_id']
            if scope not in scopes or scope not in draft:
                raise ValueError(f'{path}: unknown scope {scope}')
            if definition['source']['path'] != data['draft'] or definition['source']['pointer'] not in data['source_hashes']:
                raise ValueError(f'{path}: definition source is not checked')
            if not definition['source']['pointer'].startswith('/' + scope.replace('~', '~0').replace('/', '~1') + '/'):
                raise ValueError(f'{path}: definition source belongs to another scope')
            if any(item['observation_id'] == definition['observation_id'] for item in scopes[scope]):
                raise ValueError(f'{path}: duplicate observation ID for {scope}')
            scopes[scope].append(definition)
        for gap in data.get('gaps', []):
            scope = gap['scope_id']
            source = gap['source']
            if scope not in scopes or scope not in draft:
                raise ValueError(f'{path}: unknown gap scope {scope}')
            if source['path'] != data['draft'] or not source['pointer'].startswith('/' + scope.replace('~', '~0').replace('/', '~1') + '/'):
                raise ValueError(f'{path}: gap source belongs to another scope or draft')
            if not isinstance(resolve_pointer(draft, source['pointer']), str):
                raise ValueError(f'{path}: gap source must point to draft text')
            if not isinstance(gap.get('reasons'), list) or not gap['reasons'] or any(not isinstance(reason, str) or not reason.strip() for reason in gap['reasons']):
                raise ValueError(f'{path}: gap requires specific reasons')
            gap = dict(gap)
            field = source['pointer'].split('/')[2]
            if 'phase' not in gap and field in FIELDS:
                gap['phase'] = FIELDS[field]
            if 'phase' in gap and gap['phase'] not in FIELDS.values():
                raise ValueError(f'{path}: unknown gap phase {gap["phase"]}')
            gaps.append(gap)


def main(collect=False):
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
                body_protocol = next((i for i, text in enumerate(entry['saved_observations']) if
                                      'At source save, source reopen, converted reopen, each rebuilt edited state, restoration and restored reopen record solid body count (count, tolerance 0, expected 1)' in text), None)
                if (item.get('quantity') == 'solid bodies' and item.get('unit') == 'count' and
                        item.get('expected') == 1 and item.get('tolerance') == 0 and body_protocol is not None):
                    for phase in ('reopened', 'recomputed', 'restored'):
                        definitions.append({'scope_id': scope, 'observation_id': f'structured-{index}-{phase}',
                                            'phase': phase, 'quantity': 'body_count', 'unit': 'count',
                                            'expected': {'value': 1}, 'comparison': 'absolute', 'tolerance': 0,
                                            'source': {'path': path.relative_to(ROOT).as_posix(),
                                                       'pointer': f'/{scope}/saved_observations/{body_protocol}'},
                                            'status': 'unverified'})
                    continue
                reasons = []
                if not item.get('quantity'): reasons.append('missing quantity')
                if item.get('tolerance') is None: reasons.append('missing tolerance')
                reasons.append('structured narrative does not independently bind an executable expected value to a lifecycle phase')
                gaps.append({'scope_id': scope, 'source': {'path': path.relative_to(ROOT).as_posix(),
                             'pointer': '/' + scope + '/measurement_definitions/' + str(index)}, 'reasons': reasons})
        for scope, items in draft.get('_meta', {}).get('measurement_definitions', {}).items():
            if scope not in scopes or not isinstance(items, list):
                raise ValueError(f'{path}: invalid metadata measurement scope {scope}')
            for index, item in enumerate(items):
                gaps.append({'scope_id': scope, 'source': {'path': path.relative_to(ROOT).as_posix(),
                             'pointer': '/_meta/measurement_definitions/' + scope.replace('~', '~0').replace('/', '~1') + '/' + str(index)},
                             'reasons': ['metadata definition requires reconciliation of its quantities, expected values and lifecycle phases']})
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
    merge_normalised(scopes, gaps)
    resolve_gaps(scopes, gaps)
    if collect:
        return scopes, gaps
    phase_fields = {phase: field for field, phase in FIELDS.items()}
    dispositions = []
    given = given_phases()
    for scope, definitions in sorted(scopes.items()):
        family = scope.split(':')[1]
        draft_path = DRAFTS / (family + '.draft.json')
        draft = json.loads(draft_path.read_text(encoding='utf-8'))
        for phase, field in phase_fields.items():
            if any(item['phase'] == phase for item in definitions):
                continue
            observations = draft[scope][field]
            if not observations:
                raise ValueError(f'{scope} {phase}: no draft evidence for missing phase')
            if (scope, phase) in given:
                item = given[scope, phase]
                dispositions.append({'scope_id': scope, 'phase': phase,
                                     'source': {'path': draft_path.relative_to(ROOT).as_posix(), 'pointer': item['pointer']},
                                     'source_sha256': text_digest(resolve_pointer(draft, item['pointer'])),
                                     'quote': item['quote'], 'reason': item['reason'], 'reviewed': True})
                continue
            family = scope.split(':')[1]
            index = 1 if (scope == 'family:document:document-properties' and phase == 'edited') or scope == 'family:tables:weld-table' else 0
            if family == 'document' and phase == 'recomputed':
                reason = 'The passage requires separate edited and suppressed checkpoint inventories and corresponding independently measured source states; those comparisons are not yet bound.'
            elif family == 'properties':
                reason = 'The passage describes exploratory dependency suppression and distinguishes unsupported or stale results; no universal expected outcome is established.'
            elif family == 'state':
                reason = 'The passage requires scenario-specific state, diagnostic and checkpoint interpretation; a universal fixed outcome is not established.'
            elif family == 'interchange':
                reason = 'Restoration depends on the target retaining the original driving width; the captured passage requires checking that retained driver and baseline.'
            elif family == 'tables':
                reason = 'The passage makes linked weld expectations conditional on an established association; unsupported linkage remains unresolved.'
            else:
                reason = 'The passage requires property, configuration and linked-note expectations that have not yet been bound to this case.'
            pointer = '/' + scope.replace('~', '~0').replace('/', '~1') + '/' + field + '/' + str(index)
            dispositions.append({'scope_id': scope, 'phase': phase,
                                 'source': {'path': draft_path.relative_to(ROOT).as_posix(), 'pointer': pointer},
                                 'source_sha256': hashlib.sha256(observations[index].encode('utf-8')).hexdigest(),
                                 'reason': reason})
    write(HERE / 'PhaseDispositions.json', {'schema_version': 1, 'missing_phases': dispositions})
    write(HERE / 'Definitions.json', {'schema_version': 1, 'scopes': scopes})
    rows = [json.dumps(gap, ensure_ascii=False, allow_nan=False) for gap in gaps]
    (HERE / 'Gaps.json').write_text('{\n  "schema_version": 1,\n  "gaps": [\n    ' +
                                    ',\n    '.join(rows) + '\n  ]\n}\n', encoding='utf-8')
    total = sum(map(len, scopes.values()))
    covered = sum(bool(value) for value in scopes.values())
    answered = sum('outcome' in gap for gap in gaps)
    print(f'answered={answered} unanswered={len(gaps) - answered}')
    print(f'scopes={len(scopes)} definitions={total} scopes_with_definitions={covered} gap_records={len(gaps)}')


if __name__ == '__main__':
    main()
