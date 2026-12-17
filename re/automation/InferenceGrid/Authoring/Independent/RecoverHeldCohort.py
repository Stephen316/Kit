ï»¿# SPDX-License-Identifier: MIT
"""Plan source-bound recovery of an existing parked catalogue cohort."""
import json
import sqlite3
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from CaseEvidence import ControlTokens
from EvidenceRefill import PendingHolds, Plan
from ProgressCapture import Read, Worktree


def Recover(status_path, status_sha256, registry_path, cohort_name):
    status_path = Path(status_path).resolve(strict=True)
    status_raw = status_path.read_bytes()
    if sha256(status_raw).hexdigest() != status_sha256:
        raise ValueError('supervisor snapshot changed')
    state = json.loads(status_raw)
    cohorts = state['cohorts']
    rows = [c for c in cohorts if c['name'] == cohort_name]
    if len(rows) != 1:
        raise ValueError('unknown or ambiguous cohort')
    entry, = rows
    run = Path(entry['run']).resolve(strict=True)
    if (entry.get('started') or entry.get('settled') or entry.get('historical')
            or entry.get('launches') or entry.get('adopt_process') or not entry.get('sealed')):
        raise ValueError('cohort is not an unstarted sealed reservation')
    if entry['source_pin'] != state['source_pin']:
        raise ValueError('cohort source changed')
    Worktree(entry['source_root'], entry['source_pin'])
    for name,pin in entry['hashes'].items():
        if sha256((run/name).read_bytes()).hexdigest() != pin:
            raise ValueError('sealed cohort input changed: '+name)
    host = Path(entry['capture_host']['path']).resolve(strict=True)
    Read(host, entry['capture_host']['sha256'])
    plan = Plan(entry)
    held = PendingHolds(cohorts)
    recorded = state.get('retained_feature_holds', {})
    features = set(held.get(cohort_name, [])) | set(recorded.get(cohort_name, []))
    if not features:
        raise ValueError('cohort is not currently parked')
    prior = set()
    for cohort in cohorts:
        if cohort['name'] == cohort_name:
            break
        for sample in Plan(cohort)['samples'].values():
            if sample['application'] == 'solidworks':
                prior.update(ControlTokens(sample['case']))
    guard = status_path.parent
    claims = {}
    for path in sorted((guard/'ProgressCapture').glob('*.json')):
        raw = path.read_bytes()
        claim = json.loads(raw)
        claims[str(path)] = sha256(raw).hexdigest()
        prior.update(ControlTokens(claim['normalized']))
    registry_path = Path(registry_path).resolve(strict=True)
    with sqlite3.connect(registry_path.as_uri()+'?mode=ro', uri=True) as db:
        registry_tokens = {row[0] for row in db.execute('SELECT DISTINCT token FROM exposure')}
        prior.update(registry_tokens)
    submissions = json.loads((run/'AuthoringSubmissions.json').read_bytes())['submissions']
    grouped = defaultdict(list)
    for submission in submissions:
        for job in submission['capture']:
            grouped[job].extend(submission['samples'])
    ledger_path = run/'Store/ledger.sqlite3'
    with sqlite3.connect(ledger_path.as_uri()+'?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute('BEGIN')
        jobs = db.execute('SELECT * FROM jobs').fetchall()
        definitions = [json.loads(job['definition']) for job in jobs]
        pin = sha256(json.dumps(definitions,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if pin != entry['job_definitions_sha256']:
            raise ValueError('cohort job definitions changed')
        attempts = db.execute('SELECT job_id,number,ended,outcome FROM attempts').fetchall()
        attempted = {a['job_id'] for a in attempts}
        results = []
        for job in jobs:
            if job['kind'] != 'capture.catalogue.solidworks.batch':
                continue
            ids = grouped.get(job['id'], [])
            if not ids or len(ids) != len(set(ids)):
                raise ValueError('capture roster missing or duplicated')
            cases = []
            for identity in ids:
                sample = plan['samples'][identity]
                overlap = sorted(ControlTokens(sample['case']) & prior)
                cases.append(dict(identity=identity, feature=sample['feature'],
                                  parked=sample['feature'] in features, prior_overlap=len(overlap)))
            results.append(dict(job=job['id'], state=job['state'], attempted=job['id'] in attempted,
                                cases=cases, status='held',
                                reason='existing supervisor parks this cohort; no admission transition is established'))
        if set(grouped) != {item['job'] for item in results}:
            raise ValueError('capture jobs and sealed roster differ')
    with sqlite3.connect(registry_path.as_uri()+'?mode=ro', uri=True) as db:
        if {row[0] for row in db.execute('SELECT DISTINCT token FROM exposure')} != registry_tokens:
            raise ValueError('exposure registry changed during planning')
    if (status_path.read_bytes() != status_raw
            or {str(p) for p in (guard/'ProgressCapture').glob('*.json')} != set(claims)
            or any(sha256(Path(p).read_bytes()).hexdigest()!=pin for p,pin in claims.items())):
        raise ValueError('supervisor or claims changed during planning')
    for cohort in cohorts:
        Plan(cohort)
    Worktree(entry['source_root'], entry['source_pin'])
    return dict(status='held', cohort=cohort_name, snapshot_sha256=status_sha256,
                source_revision=entry['source_pin'], plan_sha256=entry['hashes']['AuthoringPlan.json'],
                job_definitions_sha256=entry['job_definitions_sha256'], host_sha256=entry['capture_host']['sha256'],
                hold_features=sorted(features), attempts=len(attempts), jobs=results,
                capture_authorized=False, next_step='establish a policy-supported admission for specific unresolved evidence; retain original batch and owner controls')
