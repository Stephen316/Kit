# SPDX-License-Identifier: MIT
import math
import re


# source and revision pins must use complete git and sha256 identities
# to prevent accidental reuse against a partial or unrelated input
# source receipts remain identifiers rather than evidence of acceptance
# these patterns are deliberately independent of any reader SDK
_HEX40 = re.compile(r'[0-9a-f]{40}\Z')
_HEX64 = re.compile(r'[0-9a-f]{64}\Z')


# malformed diagnostic input must fail before any candidate is emitted
def _text(value, label):
    if not isinstance(value, str) or not value:
        raise ValueError('invalid ' + label)
    return value


# hashes bind held-out checks to complete immutable source identities
def _sha(value, label, pattern):
    if not isinstance(value, str) or pattern.fullmatch(value) is None:
        raise ValueError('invalid ' + label)
    return value


# selector fields identify a typed scalar without relying on mutable feature names
def _selector(row):
    return (row['definition'], row['native_type'], row['operation'], row['parameter'], row['unit'])


# source histories must be explicit and disjoint before a rule can be considered
def _sources(rule, key):
    values = rule.get(key)
    if not isinstance(values, list) or not values:
        raise ValueError('invalid ' + key)
    return {_sha(value, key, _HEX64) for value in values}


# diagnostics are held-out matches only and never establish acceptance or promote rules
def MatchScalars(rows, catalogue, source_sha, reader_revision):
    _sha(source_sha, 'source_sha', _HEX64)
    _sha(reader_revision, 'reader_revision', _HEX40)
    if not isinstance(catalogue, dict) or catalogue.get('reader_revision') != reader_revision:
        raise ValueError('reader revision mismatch')
    if catalogue.get('scalar_schema_version') != 2:
        raise ValueError('scalar schema version mismatch; requalify catalogue')
    from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders
    rules = catalogue.get('rules')
    if not isinstance(rows, list) or not isinstance(rules, list):
        raise ValueError('rows and rules must be lists')
    checked_rows = []
    row_ids = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('invalid row')
        for key in ('owner', 'definition', 'native_type', 'operation', 'parameter'):
            _text(row.get(key), 'row ' + key)
        if row.get('unit') not in ('', 'mm', 'deg', 'ratio', 'count'):
            raise ValueError('invalid row unit')
        value = row.get('value')
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError('invalid row value')
        identity = (row['owner'], row['parameter'])
        if identity in row_ids:
            raise ValueError('duplicate row identity')
        row_ids.add(identity)
        checked_rows.append(row)
    checked_rules = []
    targets = {}
    for rule in rules:
        if not isinstance(rule, dict):
            raise ValueError('invalid rule')
        for key in ('recipe', 'field', 'definition', 'native_type', 'operation', 'parameter'):
            _text(rule.get(key), 'rule ' + key)
        units = KRecipeBuilders.get(rule['recipe'], {}).get('units', {})
        if rule['field'] not in units or rule.get('unit') != units[rule['field']] or rule['unit'] not in ('', 'mm', 'deg', 'ratio', 'count'):
            raise ValueError('invalid rule field or unit')
        training = _sources(rule, 'training_sources')
        validation = _sources(rule, 'validation_sources')
        if training & validation:
            raise ValueError('training and validation sources overlap')
        selector = _selector(rule)
        target = (rule['recipe'], rule['field'])
        targets.setdefault(selector, set()).add(target)
        checked_rules.append((rule, selector, target, training | validation))
    history = catalogue.get("exposed_sources")
    if not isinstance(history, list):
        raise ValueError("missing catalogue source history")
    known = {_sha(pin, "exposed source", _HEX64) for pin in history}
    if any(not exposed <= known for _, _, _, exposed in checked_rules):
        raise ValueError("incomplete catalogue source history")
    if source_sha in known:
        return []
    owners = {}
    for row in checked_rows:
        owners.setdefault(_selector(row), set()).add(row['owner'])
    candidates = []
    emitted = set()
    for row in checked_rows:
        if row['definition'] in ('NativeFeature', 'NativeFeatureDefinition'):
            continue
        selector = _selector(row)
        if len(owners[selector]) != 1 or len(targets.get(selector, ())) != 1:
            continue
        for rule, rule_selector, target, exposed in checked_rules:
            if selector != rule_selector or source_sha in exposed:
                continue
            identity = (row['owner'], selector, target)
            if identity in emitted:
                continue
            emitted.add(identity)
            candidates.append(dict(owner=row['owner'], definition=row['definition'],
                native_type=row['native_type'], operation=row['operation'], parameter=row['parameter'], unit=row['unit'],
                value=row['value'], recipe=rule['recipe'], field=rule['field'],
                source_sha=source_sha, reader_revision=reader_revision))
    return candidates
