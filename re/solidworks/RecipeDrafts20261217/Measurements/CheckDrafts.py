#!/usr/bin/env python3
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FIELDS = {'name', 'prerequisites', 'setup', 'controls', 'examples', 'holdout', 'invalid',
          'expected_refusal', 'saved_observations', 'reopened_observations', 'driving_edit',
          'recompute', 'restore', 'evidence', 'unresolved_questions'}


def load(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'{path}: duplicate JSON key {key}')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def main():
    errors = []
    plan = load(ROOT / 're/solidworks/PlannerCatalog/Sources/FeaturePlan.json')
    catalogue_list = [s['id'] for f in plan['families'] for s in f['subfeatures']]
    catalogue = set(catalogue_list)
    recipes = load(ROOT / 're/automation/FeatureRecipeSpecs.json')
    written = {s for r in recipes['recipes'] for s in r.get('entries', {}).get('solidworks', [])}
    expected = catalogue - written
    if len(catalogue) != len(catalogue_list): errors.append('duplicate catalogue IDs')
    if written - catalogue: errors.append('written recipe IDs absent from catalogue: ' + str(sorted(written - catalogue)))
    seen = set()
    citations = 0
    for path in sorted((HERE.parent / 'Drafts').glob('*.draft.json')):
        data = load(path)
        for scope, entry in data.items():
            if scope == '_meta': continue
            if scope in seen: errors.append(f'{scope}: duplicate draft key across files')
            seen.add(scope)
            missing = FIELDS - entry.keys()
            if missing: errors.append(f'{scope}: missing fields {sorted(missing)}')
            if entry.get('status') != 'unverified': errors.append(f'{scope}: status is not unverified')
            for citation in entry.get('evidence', {}).get('measured', []):
                citations += 1
                target = citation.get('file') if isinstance(citation, dict) else None
                if not target or not (ROOT / target).is_file(): errors.append(f'{scope}: missing measured citation {target!r}')
            examples = entry.get('examples', [])
            holdout = entry.get('holdout', {}).get('values', {})
            if not examples or not isinstance(holdout, dict) or not any(all(key in e.get('values', {}) and value != e['values'][key] for e in examples) for key, value in holdout.items()):
                errors.append(f'{scope}: holdout has no unseen value for any control')
            invalid = entry.get('invalid')
            if not isinstance(invalid, dict) or not invalid.get('id') or not invalid.get('values'):
                errors.append(f'{scope}: missing invalid case or its id/values')
    if expected - seen: errors.append('missing catalogue scopes: ' + str(sorted(expected - seen)))
    if seen - expected: errors.append('unexpected draft scopes: ' + str(sorted(seen - expected)))
    print(f'catalogue={len(catalogue)} written={len(written & catalogue)} expected_drafts={len(expected)} drafts={len(seen)} measured_citations={citations} errors={len(errors)}')
    for error in errors: print('ERROR:', error)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
