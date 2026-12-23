# SPDX-License-Identifier: MIT
"""Fail-closed promotion of pinned research evaluations, never writing or native acceptance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import subprocess
import tempfile
import tarfile
import time

from GapRanking import Compare
from NativeAcceptance.CompareDocument import SameValues, UnorderedEqual
from SourceConditions import mismatch, survey
from RuleContract import rule_hashes, unresolved, record as validate_record, verdict as validate_verdict, evaluation as validate_evaluation, pinned_bytes, reader_check

ROOT = Path(__file__).resolve().parents[5]
HEX = re.compile(r'^[0-9a-f]{64}$')
REV = re.compile(r'^[0-9a-f]{40}$')
ROLES = ('training', 'validation', 'regression', 'negative')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_json(raw):
    def unique(pairs):
        value = dict(pairs)
        if len(value) != len(pairs):
            raise ValueError('duplicate JSON key')
        return value
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))


def read_json(path):
    return parse_json(path.read_bytes())


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    fd, name = tempfile.mkstemp(prefix='.rule-gate-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        if os.name != 'nt':
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def resolve(path, base):
    p = Path(path)
    return p if p.is_absolute() else base / p


def pin(path, expected, tracked):
    raw = pinned_bytes(path, expected, ROOT)
    tracked[str(path)] = expected
    return raw


def text(value):
    return isinstance(value, str) and bool(value.strip())


def absent(value):
    if isinstance(value, dict):
        return not value or any(absent(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return not value or any(absent(item) for item in value)
    return value is None or isinstance(value, str) and not value.strip()


UNITS = {'m': 1e3, 'm2': 1e6, 'm3': 1e9, 'mm': 1, 'mm2': 1, 'mm3': 1}


def millimetres(value, factor):
    if isinstance(value, dict):
        # A nested name that states its own unit overrides the inherited one.
        return {key: millimetres(item, UNITS.get(key.rsplit('_', 1)[-1], factor)) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [millimetres(item, factor) for item in value]
    return value * factor if type(value) in (int, float) else value


def agrees(field, predicted, measured, unit=None):
    """Recompute a row outcome; only curve inventories are unordered."""
    # The shared absolute tolerance is stated in millimetres, so metre values must be scaled before comparison.
    suffix = field.rsplit('_', 1)[-1]
    unit = suffix if unit not in UNITS and suffix in UNITS else unit
    if field.rsplit('.', 1)[-1] == 'world_curves':
        factor = UNITS.get(unit, 1)
        return UnorderedEqual(millimetres(predicted, factor), millimetres(measured, factor), unique=True)
    if isinstance(predicted, dict) and isinstance(measured, dict):
        # A nested name that states its own unit overrides the inherited one.
        return predicted.keys() == measured.keys() and all(
            agrees(k, predicted[k], measured[k], None if k.rsplit('_', 1)[-1] in UNITS else unit) for k in predicted)
    if isinstance(predicted, (list, tuple)) and isinstance(measured, (list, tuple)):
        return len(predicted) == len(measured) and all(agrees('', p, m, unit) for p, m in zip(predicted, measured))
    factor = UNITS.get(unit, 1)
    return SameValues(millimetres(predicted, factor), millimetres(measured, factor))


def measured_values(evaluations, field):
    return [row['measured'] for ev in evaluations for row in ev['rows'] if row['field'] == field]


def undiscriminating(evaluations, units):
    """Fields whose whole validation could be answered by repeating one value that training already showed."""
    training, validation = evaluations.get('training', []), evaluations.get('validation', [])
    constant = {}
    for name, unit in units.items():
        answers = measured_values(validation, name)
        # Every pair is compared, because agreement within a tolerance does not carry over from one value to the next.
        fits = lambda value, others: all(agrees(name, value, other, unit) for other in others)
        repeated = next((value for value in measured_values(training, name) if fits(value, answers)), None) if answers else None
        if repeated is not None:
            shown = measured_values(training + evaluations.get('regression', []), name)
            constant[name] = not all(fits(value, shown) for value in shown)
    reasons = ['validation cannot tell the rule from a constant answer: one value of ' + name + ' that training already showed fits every validation part, although the field varies elsewhere'
               for name, varies in constant.items() if varies]
    if units and not reasons and len(constant) == len(units):
        reasons.append('validation cannot tell the rule from constant answers: training already shows every measured value')
    return reasons


def convert(report_path, output, reader_root):
    if report_path.resolve() not in {(ROOT / 're/automation/Acceptance/RetainedExtrusion' / (r + '.json')).resolve() for r in ('P03', 'P04')}:
        raise ValueError('converter accepts only committed P03/P04 report paths')
    relative = report_path.resolve().relative_to(ROOT)
    committed = subprocess.run(['git', 'show', 'HEAD:' + relative.as_posix()], cwd=ROOT, capture_output=True, check=True).stdout
    if report_path.read_bytes() != committed:
        raise ValueError('retained report differs from committed bytes')
    report = parse_json(committed)
    recipe = report['recipe']
    if report_path.name != recipe + '.json' or recipe not in ('P03', 'P04') or report['publication'] is not False or report['native_acceptance'] != 'not_established':
        raise ValueError('invalid retained report')
    impl = 're/automation/InferenceGrid/Authoring/Independent/RetainedExtrusion.py'
    tracked = {}
    pin(ROOT / impl, report['rule_sha256'], tracked)
    folders = list((ROOT / 're/automation/PairedCaptures' / recipe).glob('solidworks-*'))
    if len(folders) != 1:
        raise ValueError('retained capture directory ambiguous')
    folder = folders[0]
    pin(folder / 'measurements.json', report['measurement_sha256'], tracked)
    pin(folder / 'receipt.json', report['capture_receipt_sha256'], tracked)
    receipt = read_json(folder / 'receipt.json')
    expected = {row['sha256']: row['file'] for row in receipt['native_files']}
    controls = report['controls']
    if not expected or len(expected) != len(receipt['native_files']) or len(controls) != len(expected) or {c['source_sha256'] for c in controls} != set(expected):
        raise ValueError('retained report dropped controls')
    fields = sorted(set.intersection(*(set(c['comparisons']['reader']['checks']) for c in controls)))
    if not fields:
        raise ValueError('retained report has no shared fields')
    rows = []
    for c in controls:
        source = c['source_sha256']
        pin(folder / expected[source], source, tracked)
        if c['control'] != expected[source]:
            raise ValueError('retained source name changed')
        for field in fields:
            check = c['comparisons']['reader']['checks'][field]
            rows.append(dict(source_sha256=source, measurement_sha256=report['measurement_sha256'], field=field,
                             source_path=str((folder / expected[source]).resolve()), measurement_path=str((folder / 'measurements.json').resolve()),
                             predicted=check['predicted'], measured=check['measured'], matched=check['matched'], reason=None))
    implementation = [dict(path=impl, sha256=report['rule_sha256'])]
    evidence = [dict(path=str(p), sha256=h) for p, h in tracked.items() if p != ROOT / impl]
    pin(report_path.resolve(), digest(committed), tracked)
    for input_path, expected_hash in list(tracked.items()):
        pin(input_path, expected_hash, {})
    evidence.append(dict(path=str(report_path.resolve()), sha256=digest(committed)))
    rule_id = 'retained-extrusion-' + recipe.lower()
    evaluation = dict(schema_version=1, rule_id=rule_id, family='extrusion', rule_sha256=report['rule_sha256'],
                      implementation=implementation, reader_revision=report['reader_revision'], role='training',
                      lineage='retained-' + recipe.lower(), rows=rows, roster=sorted(expected), evidence=evidence,
                      publication=False, native_acceptance='not_established')
    output.mkdir(parents=True, exist_ok=False)
    evaluation_path = output / 'Training.json'
    atomic(evaluation_path, evaluation)
    record = dict(schema_version=1, rule_id=rule_id, family='extrusion', statement='Retained extrusion observations',
                  status='candidate', fields=[dict(name=f, type='observed', unit='as_reported', encoding='as_reported') for f in fields],
                  conditions={'recipe': recipe, 'container_version': 'unresolved', 'generation': 'unresolved', 'native_class': 'unresolved', 'schema': 'unresolved'}, implementation=implementation, reader_revision=report['reader_revision'],
                  reader_root=str(reader_root.resolve()), reader_files=[dict(path='src/convert/__init__.py', sha256=digest((reader_root / 'src/convert/__init__.py').read_bytes()))],
                  evaluations=[dict(path=str(evaluation_path.resolve()), sha256=digest(evaluation_path.read_bytes()), role='training')],
                  counterexamples=[], uncertainty=['Disclosed training controls are not independent validation'], write_rule=False)
    atomic(output / 'Knowledge.json', record)


def assess(record_path, baseline_path, candidate_path, previous, on_sources, record_bytes=None, related=()):
    """Apply every evidence check. With record_bytes, recheck stored evidence without ranking repair credit."""
    reasons, contradictions, tracked = [], [], {}
    def problem(message):
        reasons.append(message)
    def read_tracked(path):
        raw = path.read_bytes()
        tracked[path] = digest(raw)
        return parse_json(raw)
    record = read_tracked(record_path) if record_bytes is None else parse_json(record_bytes)
    if not isinstance(record, dict):
        raise ValueError('knowledge record must be an object')
    try:
        validate_record(record)
    except (ValueError, TypeError, KeyError) as error:
        problem('knowledge schema: ' + str(error))
    readable = False
    try:
        reader_check(record)
        readable = True
    except (OSError, ValueError, TypeError, KeyError) as error:
        problem('reader: ' + str(error))
    rule_id = record.get('rule_id')
    if record.get('schema_version') != 1 or not text(rule_id) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', rule_id):
        problem('invalid knowledge record identity or schema')
    if not text(record.get('family')) or not text(record.get('statement')) or record.get('status') not in ('candidate', 'validated'):
        problem('incomplete or retired knowledge record')
    if record.get('write_rule') is not False:
        problem('write_rule must be false')
    if not isinstance(record.get('conditions'), dict) or not record['conditions'] or not isinstance(record.get('uncertainty'), list) or not isinstance(record.get('counterexamples'), list):
        problem('missing knowledge conditions, counterexamples or uncertainty')
    elif unresolved(record['conditions']):
        problem('unresolved knowledge condition')
    if record.get('counterexamples'):
        contradictions.append('knowledge record contains counterexamples')
    revision = record.get('reader_revision')
    if not isinstance(revision, str) or not REV.fullmatch(revision):
        problem('invalid reader revision')
    fields = record.get('fields')
    if not isinstance(fields, list) or not fields or any(not isinstance(f, dict) or any(not text(f.get(k)) for k in ('name', 'type', 'unit', 'encoding')) for f in fields):
        problem('empty or invalid fields')
        fields = []
    names = [f['name'] for f in fields]
    units = {f['name']: f['unit'] for f in fields}
    if len(names) != len(set(names)):
        problem('duplicate fields')
    implementation = record.get('implementation')
    if not isinstance(implementation, list) or not implementation:
        problem('missing implementation')
        implementation = []
    impl_hashes = []
    for entry in implementation:
        try:
            path = Path(entry['path'])
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('implementation path must be repository relative')
            pin(ROOT / path, entry['sha256'], tracked)
            impl_hashes.append(entry['sha256'])
        except (OSError, KeyError, TypeError, ValueError) as e:
            problem('implementation: ' + str(e))
    rule_shas = rule_hashes(implementation, revision) if impl_hashes and len(impl_hashes) == len(implementation) else set()
    evaluations = {}
    evidence_level = 'none'
    refs = record.get('evaluations')
    if not isinstance(refs, list) or not refs:
        problem('missing evaluations')
        refs = []
    for ref in refs:
        try:
            role = ref['role']
            if role not in ROLES:
                raise ValueError('invalid evaluation role')
            path = resolve(ref['path'], ROOT)
            raw = pin(path, ref['sha256'], tracked)
            ev = parse_json(raw)
            if not isinstance(ev, dict):
                raise ValueError(role + ': evaluation must be an object')
            try:
                validate_evaluation(ev)
            except (ValueError, TypeError, KeyError) as error:
                problem(role + ': evaluation schema: ' + str(error))
            for item in ev.get('harness_and_dependencies', []) + [ev[name] for name in ('manifest', 'case_metadata_manifest') if name in ev]:
                try:
                    pin(resolve(item['path'], ROOT), item['sha256'], tracked)
                except (OSError, KeyError, TypeError, ValueError) as error:
                    problem(role + ': producer dependency: ' + str(error))
            evaluations.setdefault(role, []).append(ev)
            if (ev['schema_version'] != 1 or ev['role'] != role or ev['rule_id'] != rule_id or ev['family'] != record.get('family')
                    or ev['implementation'] != implementation or ev['rule_sha256'] not in rule_shas):
                problem(role + ': rule identity or implementation mismatch')
            if ev['reader_revision'] != revision:
                problem(role + ': mismatched reader revision')
            if ev['publication'] is not False or ev['native_acceptance'] != 'not_established':
                problem(role + ': invalid publication or native acceptance')
            if not text(ev['lineage']):
                problem(role + ': missing lineage')
            if role == 'validation':
                level = ev.get('validation_evidence')
                if level not in ('blind', 'disclosed_disjoint'):
                    problem('validation: missing or invalid evidence level')
                elif evidence_level == 'none' or level == 'disclosed_disjoint':
                    evidence_level = level
            on_sources(role, rule_id, ev.get('rule_id'), record.get('family'), ev.get('lineage'), ev.get('roster'))
            roster, rows = ev['roster'], ev['rows']
            if not isinstance(roster, list) or not roster or any(not isinstance(x, str) or not HEX.fullmatch(x) for x in roster) or len(set(roster)) != len(roster):
                problem(role + ': empty or invalid roster')
                roster = []
            if not isinstance(rows, list) or not rows:
                problem(role + ': missing rows')
                rows = []
            seen = set()
            evidence_hashes = set()
            for item in ev.get('evidence', []):
                try:
                    pin(resolve(item['path'], path.parent), item['sha256'], tracked)
                    evidence_hashes.add(item['sha256'])
                except (OSError, KeyError, TypeError, ValueError) as error:
                    problem(role + ': evidence: ' + str(error))
            seen_sources = set()
            for row in rows:
                try:
                    source, measurement, field = row['source_sha256'], row['measurement_sha256'], row['field']
                    if not isinstance(source, str) or not isinstance(field, str):
                        raise ValueError('source and field must be strings')
                    seen_sources.add(source)
                    if source not in roster or (role in ('training', 'validation') and field not in names) or not isinstance(measurement, str) or not HEX.fullmatch(measurement):
                        problem(role + ': row has unknown source, field or invalid measurement hash')
                    try:
                        for path_key, expected in (('source_path', source), ('measurement_path', measurement)):
                            ref_path = row.get(path_key)
                            if not text(ref_path):
                                raise ValueError('missing ' + path_key)
                            pin(ref_path if ref_path.startswith('tar:') else resolve(ref_path, ROOT), expected, tracked)
                    except (OSError, KeyError, TypeError, ValueError, tarfile.TarError) as error:
                        problem(role + ': missing source or measurement evidence file for ' + source + '/' + field + ': ' + str(error))
                    key = (source, field)
                    if key in seen:
                        problem(role + ': duplicate source/field row')
                    seen.add(key)
                    matched = row['matched']
                    if matched is None:
                        problem(role + ': held row ' + source + '/' + field + ': ' + str(row.get('reason') or 'missing reason'))
                    elif type(matched) is not bool:
                        problem(role + ': invalid matched value')
                    elif matched is False:
                        if role == 'negative':
                            problem('negative hypothesis was not rejected at ' + source + '/' + field)
                        else:
                            contradictions.append(role + ': measured contradiction at ' + source + '/' + field)
                    if 'predicted' not in row or 'measured' not in row:
                        problem(role + ': incomplete row values')
                    elif type(matched) is bool and (absent(row['predicted']) or absent(row['measured'])):
                        problem(role + ': outcome claimed without a value at ' + source + '/' + field)
                    elif type(matched) is bool and matched is not (agrees(field, row['predicted'], row['measured'], units.get(field)) is (role != 'negative')):
                        problem(role + ': reported outcome disagrees with its values at ' + source + '/' + field)
                except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as error:
                    problem(role + ': invalid row: ' + str(error))
            if set(roster) != seen_sources:
                problem(role + ': roster source without a row or dropped control')
            if role in ('training', 'validation') and any((source, field) not in seen for source in roster for field in names):
                problem(role + ': dropped field control')
        except (OSError, KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError) as e:
            problem('evaluation: ' + str(e))
    try:
        for reason in undiscriminating(evaluations, units):
            problem(reason)
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError) as error:
        problem('validation: invalid rows: ' + str(error))
    claimed = record.get('conditions')
    if readable and isinstance(claimed, dict) and all(k in claimed for k in ('container_version', 'generation', 'native_class', 'schema')) and not unresolved(claimed):
        # Conditions are claims until every training and validation original is shown to have them.
        sources = {}
        for ev in evaluations.get('training', []) + evaluations.get('validation', []):
            for row in ev.get('rows', []):
                if isinstance(row, dict) and text(row.get('source_path')) and isinstance(row.get('source_sha256'), str):
                    sources[row['source_sha256']] = row['source_path']
        try:
            pairs = [[path, source] for source, path in sorted(sources.items())]
            for (path, source), part in zip(pairs, survey(record['reader_root'], pairs), strict=True):
                why = mismatch(claimed, part)
                if why:
                    problem('conditions are not shown by ' + source + ': ' + why)
        except (OSError, ValueError, KeyError, TypeError) as error:
            problem('conditions: ' + str(error))
    for role in ('training', 'validation', 'negative'):
        if role not in evaluations:
            problem('missing ' + role + ' evaluation')
    for train in evaluations.get('training', []):
        for val in evaluations.get('validation', []):
            if set(train.get('roster', [])) & set(val.get('roster', [])):
                problem('training and validation source overlap')
            if train.get('lineage') == val.get('lineage'):
                problem('training and validation lineage overlap')
    disclosed = set()
    for role in ('training', 'regression', 'negative'):
        for other in evaluations.get(role, []):
            sources = {x for x in other.get('roster', []) if isinstance(x, str)}
            # Wrong hypotheses may be scored on the validation cohort itself, in the same campaign.
            same = [val for val in evaluations.get('validation', []) if role == 'negative' and val.get('lineage') == other.get('lineage')]
            if not same:
                disclosed |= sources
            for val in evaluations.get('validation', []):
                if role != 'training' and val not in same:
                    if sources & set(val.get('roster', [])):
                        problem(role + ' and validation source overlap')
                    if role == 'regression' and other.get('lineage') == val.get('lineage'):
                        problem('regression and validation lineage overlap')
    for val in evaluations.get('validation', []):
        if any((p.get('rule_id') == rule_id or rule_id in p.get('validation_rule_ids', [])) and p.get('status') != 'validated' and val.get('lineage') in p.get('validation_lineages', []) for p in previous):
            problem('validation lineage retired by an earlier failed version')
        for p in previous:
            used = set(p.get('disclosed_sources', [])) | (set() if p.get('status') == 'validated' else set(p.get('validation_sources', [])))
            if (p.get('rule_id') == rule_id or rule_id in p.get('validation_rule_ids', [])) and used & set(val.get('roster', [])):
                problem('validation source already used by an earlier version')
        for p in related:
            if p.get('family', record.get('family')) != record.get('family'):
                continue
            cohort = set(val.get('roster', []))
            if p.get('status') != 'validated' and cohort & set(p.get('validation_sources', [])):
                problem('validation source already failed for another rule of this family')
            if val.get('validation_evidence') == 'blind' and cohort & set(p.get('disclosed_sources', [])):
                problem('blind validation source was disclosed to another rule of this family')
    comparison = None
    credited = []
    if bool(baseline_path) != bool(candidate_path):
        problem('both rankings must be supplied together')
    elif baseline_path is None:
        if record.get('claimed_repairs') and record_bytes is None:
            problem('claimed repairs require both rankings')
    else:
        try:
            before, after = read_tracked(baseline_path), read_tracked(candidate_path)
            if after.get('reader_revision') != revision or not isinstance(before.get('reader_revision'), str) or not REV.fullmatch(before['reader_revision']):
                problem('ranking reader revision mismatch')
            comparison = Compare(before, after)
            for source, result in comparison['parts'].items():
                if result['refused']:
                    problem('ranking comparison refused ' + source + ': ' + result['refused'])
            for claim in record.get('claimed_repairs', []):
                source, gap, field = claim['source_sha256'], claim['gap'], claim['field']
                validation = [r for ev in evaluations.get('validation', []) for r in ev.get('rows', [])]
                ranked = [r for r in before['ranked'] if r.get('gap') == gap]
                if (len(ranked) != 1 or ranked[0].get('field') != field or
                        gap not in comparison['parts'].get(source, {}).get('closed', []) or
                        not any(r.get('source_sha256') == source and r.get('field') == field and r.get('matched') is True for r in validation)):
                    problem('claimed repair is not a closed gap with a matching validation row')
                else:
                    credited.append(claim)
        except (OSError, KeyError, TypeError, ValueError) as e:
            problem('ranking comparison: ' + str(e))
    for path, expected in tracked.items():
        try:
            pin(path, expected, {})
        except (OSError, ValueError) as e:
            problem('input changed during evaluation: ' + str(e))
    status = 'held' if reasons else 'contradicted' if contradictions else 'validated'
    return dict(status=status, disclosed_sources=sorted(disclosed), evidence_level=evidence_level if status == 'validated' else 'none', rule_id=rule_id, reasons=reasons + contradictions, input_sha256={str(k): v for k, v in tracked.items()},
                ranking_comparison=comparison, credited_repairs=credited if status == 'validated' else [],
                acceptance={'field': status, 'feature': 'not_established', 'recipe': 'not_established',
                            'document': 'not_established', 'product': 'not_established'},
                write_rule=False, native_acceptance='not_established')


def versions(history):
    """Read published gate versions. The connection is writable only to roll back what a killed writer left behind."""
    db = sqlite3.connect(history.resolve().as_uri() + '?mode=rw', uri=True, timeout=30)
    try:
        row = db.execute('SELECT state FROM history WHERE id=1').fetchone()
    except sqlite3.OperationalError as error:
        if 'no such table' in str(error):
            return []
        raise
    finally:
        db.close()
    state = parse_json(row[0]) if row else dict(versions=[])
    if not isinstance(state.get('versions'), list) or (row and not state['versions']):
        raise ValueError('invalid gate history: ' + str(history))
    return state['versions']


def run(record, baseline, candidate, store, operation_key=None, related=None):
    if operation_key is not None and not HEX.fullmatch(operation_key):
        raise ValueError("invalid operation key")
    store.mkdir(parents=True, exist_ok=True)
    if (store / 'RuleGate.json').exists():
        raise ValueError('legacy JSON gate history requires offline migration; refusing to discard retired lineages')
    # A separate SQLite database holds the cross-process lock while state commits.
    lock = sqlite3.connect(store / 'GateLock.sqlite3', timeout=3600, isolation_level=None)
    db = sqlite3.connect(store / 'GateHistory.sqlite3', timeout=30, isolation_level=None)
    try:
        lock.execute('PRAGMA journal_mode=DELETE')
        lock.execute('PRAGMA synchronous=FULL')
        lock.execute('CREATE TABLE IF NOT EXISTS gate_lock (id INTEGER PRIMARY KEY)')
        lock.execute('BEGIN IMMEDIATE')
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY CHECK(id=1), state BLOB NOT NULL)')
        row = db.execute('SELECT state FROM history WHERE id=1').fetchone()
        state = parse_json(row[0]) if row else dict(schema_version=1, versions=[])
        if state.get('schema_version') != 1 or not isinstance(state.get('versions'), list) or (row and not state['versions']):
            raise ValueError('invalid gate history; refusing to overwrite')
        def publish():
            raw = json.dumps(state, sort_keys=True, allow_nan=False).encode()
            db.execute('BEGIN IMMEDIATE')
            try:
                db.execute('INSERT OR REPLACE INTO history VALUES (1, ?)', (raw,))
                db.execute('COMMIT')
            except BaseException:
                db.execute('ROLLBACK')
                raise
        prior = list(state['versions'])
        current = dict(version=len(prior) + 1, operation_key=operation_key, status='held', reasons=['evaluation interrupted or not completed'],
                       rule_id=None, validation_lineages=[], validation_sources=[], disclosed_sources=[], validation_rule_ids=[], write_rule=False, native_acceptance='not_established',
                       acceptance=dict(field='held', feature='not_established', recipe='not_established', document='not_established', product='not_established'))
        state['versions'].append(current)
        publish()
        def sources(role, rule_id, evidence_rule_id, family, lineage, roster):
            # Published before any conclusion, so an interrupted attempt still retires what it read.
            current['rule_id'], current['family'] = rule_id, family
            listed = {x for x in roster if isinstance(x, str)} if isinstance(roster, list) else set()
            kind = 'validation_sources' if role == 'validation' else 'disclosed_sources'
            current[kind] = sorted(set(current[kind]) | listed)
            if role != 'validation':
                return publish()
            for identity in (rule_id, evidence_rule_id):
                if text(identity) and identity not in current['validation_rule_ids']:
                    current['validation_rule_ids'].append(identity)
            if text(lineage) and lineage not in current['validation_lineages']:
                current['validation_lineages'].append(lineage)
            publish()
        try:
            others = [v for path in sorted(related.glob('*/GateHistory.sqlite3')) if path.parent.resolve() != store.resolve()
                      for v in versions(path)] if related else []
            result = assess(record, baseline, candidate, prior, sources, related=others)
        except (OSError, KeyError, TypeError, ValueError, RecursionError, sqlite3.Error) as e:
            result = dict(status='held', reasons=['invalid or missing input: ' + str(e)], write_rule=False,
                          native_acceptance='not_established', acceptance=dict(field='held', feature='not_established', recipe='not_established', document='not_established', product='not_established'))
        current.update(result)
        marker = os.environ.get('RULE_GATE_TEST_BEFORE_PUBLISH')
        if marker:
            Path(marker).write_text('ready\n')
            while Path(marker).exists():
                time.sleep(0.05)
        for path, expected in result.get('input_sha256', {}).items():
            try:
                pin(path, expected, {})
            except (OSError, ValueError) as error:
                current['status'] = 'held'
                current['reasons'].append('input changed before publication: ' + str(error))
                current['acceptance']['field'] = 'held'
                current['credited_repairs'] = []
        current['evidence_level'] = current.get('evidence_level', 'none') if current['status'] == 'validated' else 'none'
        try:
            record_bytes = record.read_bytes()
            if digest(record_bytes) != result.get('input_sha256', {}).get(str(record)):
                raise ValueError('knowledge record changed or was not read during evaluation')
            candidate = validate_record(parse_json(record_bytes))
            exchange = dict(schema_version=1, rule_id=candidate['rule_id'], knowledge_sha256=digest(record_bytes),
                            verdict=current['status'], reasons=current['reasons'], evaluations=candidate['evaluations'],
                            evidence_level=current['evidence_level'], write_rule=False)
            current['exchange'] = validate_verdict(exchange)
        except (OSError, ValueError, TypeError, KeyError) as error:
            current['status'] = 'held'
            current['evidence_level'] = 'none'
            current['acceptance']['field'] = 'held'
            current['reasons'].append('cannot construct exchange verdict: ' + str(error))
        publish()
        print(json.dumps(current, sort_keys=True))
        return {'validated': 0, 'contradicted': 2, 'held': 3}[current['status']]

    finally:
        db.close()
        lock.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    c = sub.add_parser('convert-retained')
    c.add_argument('--report', type=Path, required=True)
    c.add_argument('--output', type=Path, required=True)
    c.add_argument('--reader-root', type=Path, required=True)
    g = sub.add_parser('evaluate')
    for key in ('record', 'store'):
        g.add_argument('--' + key, type=Path, required=True)
    for key in ('baseline', 'candidate'):
        g.add_argument('--' + key, type=Path)
    g.add_argument('--operation-key')
    g.add_argument('--related', type=Path, help='folder of gate stores whose used validation cohorts also count')
    args = parser.parse_args()
    try:
        if args.command == 'convert-retained':
            convert(args.report, args.output, args.reader_root)
            print('training contract created')
            return 0
        return run(args.record.resolve(), args.baseline.resolve() if args.baseline else None, args.candidate.resolve() if args.candidate else None, args.store.resolve(), args.operation_key, args.related.resolve() if args.related else None)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, subprocess.SubprocessError) as e:
        print('rule gate refused: ' + str(e), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
