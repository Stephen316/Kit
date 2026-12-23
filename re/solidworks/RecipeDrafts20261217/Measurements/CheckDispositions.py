#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that every measurement passage has a check or a specific written reason. Reads only."""
import argparse
from collections import defaultdict
import json

import ExtractDefinitions as extract

OUTCOMES = {'checked', 'partly_checked', 'not_checkable'}
KEYS = {'text_sha256', 'outcome', 'quote', 'reason', 'covered_by'}


def passages(family=None):
    """Group the gap records of each family by the exact passage they describe."""
    scopes, gaps = extract.main(collect=True)
    found, documents = defaultdict(list), {}
    for gap in gaps:
        name, source = gap['scope_id'].split(':')[1], gap['source']
        if family and name != family:
            continue
        if source['path'] not in documents:
            documents[source['path']] = json.loads((extract.ROOT / source['path']).read_text(encoding='utf-8'))
        value = extract.resolve_pointer(documents[source['path']], source['pointer'])
        found[name, gap['text_sha256']].append((gap, value))
    return scopes, found


def prose(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def check(family=None):
    scopes, found = passages(family)
    errors, answers, reasons = [], {}, defaultdict(set)
    names = sorted(p.stem for p in (extract.HERE / 'Normalised').glob('*.json') if not family or p.stem == family)
    for name in names:
        data = json.loads((extract.HERE / 'Normalised' / (name + '.json')).read_text(encoding='utf-8'))
        for item in data.get('dispositions', []):
            answers[name, item.get('text_sha256')] = item
        for definition in data['definitions']:
            if definition.get('status') != 'unverified':
                errors.append(f"{name}: {definition['observation_id']} is not marked unverified")
    for key in sorted(answers.keys() - found.keys(), key=str):
        errors.append(f'{key[0]}: disposition for a passage that has no record: {key[1]}')
    for key, rows in sorted(found.items()):
        name, digest = key
        item, text = answers.get(key), prose(rows[0][1])
        where = f"{name}: {digest[:12]} ({rows[0][0]['source']['pointer']})"
        if item is None:
            errors.append(where + ': no disposition')
            continue
        outcome = item.get('outcome')
        if outcome not in OUTCOMES or set(item) - KEYS:
            errors.append(where + ': unknown outcome or key')
            continue
        for named in item.get('covered_by', []):
            scope, _, identity = named.partition('#')
            if not any(d['observation_id'] == identity for d in scopes.get(scope, [])):
                errors.append(where + ': covered_by names no definition: ' + named)
        if outcome != 'not_checkable':
            for gap, _ in rows:
                if not gap.get('checks'):
                    errors.append(where + f": {outcome}, but {gap['scope_id']} {gap['source']['pointer']} has no check")
        if outcome != 'checked':
            reason, quote = item.get('reason', ''), item.get('quote', '')
            if len(quote) < 8 or quote not in text:
                errors.append(where + ': quote is not an exact part of the passage')
            if len(reason) < 40:
                errors.append(where + ': reason is missing or too short to be specific')
            reasons[name, reason].add(digest)
    given = extract.given_phases()
    for scope, definitions in sorted(scopes.items()):
        name = scope.split(':')[1]
        if family and name != family:
            continue
        draft = json.loads((extract.DRAFTS / (name + '.draft.json')).read_text(encoding='utf-8'))
        for field, phase in extract.FIELDS.items():
            item, present = given.get((scope, phase)), any(d['phase'] == phase for d in definitions)
            if item is None and not present:
                errors.append(f'{scope}: {phase} has neither a check nor a reviewed reason')
            elif item is not None and present:
                errors.append(f'{scope}: {phase} has a check, so its phase reason must go')
            elif item is not None:
                if not item['pointer'].startswith(f'/{scope}/{field}/') or len(item['quote']) < 8 or len(item['reason']) < 40 \
                        or item['quote'] not in prose(extract.resolve_pointer(draft, item['pointer'])):
                    errors.append(f'{scope}: {phase} reason does not quote its own passage')
    for (name, reason), texts in sorted(reasons.items()):
        if len(texts) > 6:
            errors.append(f'{name}: one reason is reused for {len(texts)} different passages: {reason[:80]}')
    return errors, found, answers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--family')
    parser.add_argument('--list-open', action='store_true', help='print each unanswered passage with every place it occurs')
    args = parser.parse_args()
    errors, found, answers = check(args.family)
    if args.list_open:
        scopes, _ = passages(args.family)
        rows = []
        for (name, digest), group in sorted(found.items(), key=lambda kv: kv[1][0][0]['source']['pointer']):
            if (name, digest) in answers:
                continue
            places = {(g['scope_id'], g['source']['path'], g['source']['pointer']): g for g, _ in group}
            rows.append(dict(family=name, text_sha256=digest, text=group[0][1], recorded_reasons=sorted({r for g, _ in group for r in g['reasons']}),
                             places=[dict(scope_id=s, path=p, pointer=q, phase=g.get('phase'),
                                          checks=[d['observation_id'] for d in scopes[s] if d['source'] == g['source']])
                                     for (s, p, q), g in places.items()]))
        print(json.dumps(rows, indent=1, ensure_ascii=False))
        return 0
    records = sum(map(len, found.values()))
    done = sum(len(v) for k, v in found.items() if k in answers)
    print(f'records={records} passages={len(found)} answered_records={done} errors={len(errors)}')
    for error in errors:
        print('ERROR:', error)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
