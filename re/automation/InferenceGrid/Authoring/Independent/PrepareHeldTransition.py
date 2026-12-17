# SPDX-License-Identifier: MIT
"""Prepare an offline transition request for an owner-held catalogue cohort."""
import json
import sqlite3
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from ClassifyCompletedOverlap import Classify
from EvidenceRefill import PendingHolds, Plan
from ProgressCapture import Read, Worktree


def Prepare(status_path, status_sha256, overlap_path, overlap_sha256, evidence_path, evidence_sha256, cohort_name):
    status_path = Path(status_path).resolve(strict=True)
    status = Read(status_path, status_sha256)
    proof = Read(Path(overlap_path).resolve(strict=True), overlap_sha256)
    evidence = Read(Path(evidence_path).resolve(strict=True), evidence_sha256)
    if proof != Classify(status_path, status_sha256, cohort_name):
        raise ValueError('completed-overlap proof is stale or differs')
    entries = [e for e in status['cohorts'] if e['name'] == cohort_name]
    if len(entries) != 1:
        raise ValueError('cohort not uniquely owned')
    entry, = entries
    holds = PendingHolds(status['cohorts']).get(cohort_name, [])
    if not holds or sorted(holds) != sorted(status.get('retained_feature_holds', {}).get(cohort_name, [])):
        raise ValueError('current owner hold does not match cohort')
    if entry.get('started') or entry.get('settled') or entry.get('launches') or entry.get('adopt_process'):
        raise ValueError('cohort is not an unstarted owner reservation')
    if entry['source_pin'] != status['source_pin']:
        raise ValueError('owner source revision changed')
    Worktree(entry['source_root'], entry['source_pin'])
    run = Path(entry['run']).resolve(strict=True)
    for name,pin in entry['hashes'].items():
        if sha256((run/name).read_bytes()).hexdigest() != pin:
            raise ValueError('original owner artifact changed: '+name)
    Read(Path(entry['capture_host']['path']).resolve(strict=True), entry['capture_host']['sha256'])
    plan = Plan(entry)
    active = []
    for cohort in status['cohorts']:
        ledger = Path(cohort['run'])/'Store/ledger.sqlite3'
        if ledger.resolve(strict=True) != ledger:
            raise ValueError('owner ledger redirected')
        with sqlite3.connect(ledger.as_uri()+'?mode=ro', uri=True) as db:
            if db.execute('SELECT 1 FROM attempts WHERE ended IS NULL LIMIT 1').fetchone():
                active.append(cohort['name'])
    submissions = json.loads((run/'AuthoringSubmissions.json').read_bytes())['submissions']
    by_job = defaultdict(list)
    for submission in submissions:
        for job in submission['capture']:
            by_job[job].extend(submission['samples'])
    ledger = run/'Store/ledger.sqlite3'
    with sqlite3.connect(ledger.as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory = sqlite3.Row
        db.execute('BEGIN')
        jobs = db.execute('SELECT * FROM jobs').fetchall()
        definitions = [json.loads(j['definition']) for j in jobs]
        if sha256(json.dumps(definitions,sort_keys=True,separators=(',',':')).encode()).hexdigest() != entry['job_definitions_sha256']:
            raise ValueError('original owner job definitions changed')
        attempted = {r[0] for r in db.execute('SELECT DISTINCT job_id FROM attempts')}
    matches = {}
    for recipe, experiment in evidence.get('experiments', {}).items():
        for selected in experiment.get('cases', []):
            identity = selected['identity']
            if identity not in plan['samples'] or selected['selection'] != plan['samples'][identity]:
                continue
            valid = []
            for finding in experiment.get('findings', []):
                source = Path(finding['working_path']).read_bytes()
                if sha256(source).hexdigest() != finding['source'] or not finding.get('reason'):
                    raise ValueError('unresolved finding source changed')
                if recipe not in finding.get('alternatives', []):
                    raise ValueError('case is not tied to unresolved finding')
                valid.append(dict(source=finding['source'],document=finding['document'],reason=finding['reason']))
            if valid:
                matches[identity] = valid
    proof_cases = {c['identity']:c for c in proof['cases']}
    jobs_out = []
    for job, ids in sorted(by_job.items()):
        if len(ids) != len(set(ids)) or any(i not in plan['samples'] or i not in proof_cases for i in ids):
            raise ValueError('invalid original batch roster')
        jobs_out.append(dict(job=job, cases=ids, attempted=job in attempted,
                             exact_evidence_cases=sorted(i for i in ids if i in matches),
                             semantic_fresh_cases=sorted(i for i in ids if proof_cases[i]['semantic_fresh_in_registered_scope']),
                             status='held'))
    # The current guard has no durable held-cohort budget admission contract.
    valid_budget = False
    blockers = ['existing supervisor has no held-cohort admission transition']
    if (status_path.parent/'Stop.json').exists():
        blockers.append('operator stop is present')
    if not valid_budget:
        blockers.append('no owner-bound unconsumed cumulative recovery allowance')
    if active:
        blockers.append('live controller attempts remain')
    if attempted:
        blockers.append('cohort contains prior attempts requiring owner recovery')
    if not matches:
        blockers.append('no unresolved finding maps to an exact original cohort case')
    if Read(status_path,status_sha256) != status:
        raise ValueError('owner snapshot changed')
    Read(Path(overlap_path).resolve(strict=True),overlap_sha256)
    Read(Path(evidence_path).resolve(strict=True),evidence_sha256)
    Worktree(entry['source_root'],entry['source_pin'])
    return dict(status='held', cohort=cohort_name, snapshot_sha256=status_sha256,
                overlap_sha256=overlap_sha256, evidence_sha256=evidence_sha256,
                source_revision=entry['source_pin'], host_sha256=entry['capture_host']['sha256'],
                job_definitions_sha256=entry['job_definitions_sha256'], held_features=holds,
                live_attempt_cohorts=active, budget_configured=valid_budget,
                exact_case_evidence=matches, jobs=jobs_out, blockers=blockers,
                owner_rechecks_required=['operator stop and pool pauses', 'native process custody',
                                         'memory and host admission', 'no-progress and live leases',
                                         'unregistered prior captures', 'durable cumulative allowance'],
                capture_authorized=False, state_change_authorized=False)
