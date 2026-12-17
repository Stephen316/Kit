# SPDX-License-Identifier: MIT
"""Owner-bound precharge contract for a supervisor's original cohort launch."""
import json
import sqlite3
from hashlib import sha256
from pathlib import Path

from PrepareHeldTransition import Prepare
from EvidenceRefill import PendingHolds
from HeldCohortAllowance import HeldCohortAllowance
from ProgressCapture import Read


def Admit(status_path, status_sha256, deployment_path, deployment_sha256, guard_path, guard_sha256,
          transition_path, transition_sha256, overlap_path, overlap_sha256, evidence_path, evidence_sha256,
          policy_path, policy_sha256, allowance_directory):
    """Precharge only the whole original runnable set; caller must use the existing guarded launch."""
    status_path = Path(status_path).resolve(strict=True)
    status = Read(status_path,status_sha256)
    deployment_path = Path(deployment_path).resolve(strict=True)
    if deployment_path != status_path.parent/'CombinedDeployment.json':
        raise ValueError('deployment is not the active owner deployment')
    deployment = Read(deployment_path,deployment_sha256)
    transition = Read(Path(transition_path).resolve(strict=True),transition_sha256)
    overlap = Read(Path(overlap_path).resolve(strict=True),overlap_sha256)
    policy = Read(Path(policy_path).resolve(strict=True),policy_sha256)
    guard = Path(guard_path).resolve(strict=True)
    directory = Path(allowance_directory).resolve(strict=True)
    if guard != status_path.parent/'GuardCombined.py' or sha256(guard.read_bytes()).hexdigest() != guard_sha256:
        raise ValueError('supervisor guard changed')
    binding = dict(policy_sha256=policy_sha256, directory=str(directory),guard_sha256=guard_sha256,
                   transition_sha256=transition_sha256, overlap_sha256=overlap_sha256,
                   evidence_sha256=evidence_sha256, cohort=policy['cohort'])
    if deployment.get('held_recovery_allowance') != binding:
        return dict(status='held',reason='pinned owner deployment does not bind this allowance and guard',capture_authorized=False)
    name = policy['cohort']
    matches = [e for e in status['cohorts'] if e['name']==name]
    if len(matches) != 1:
        raise ValueError('unknown owner cohort')
    entry, = matches
    if (policy['status_sha256'] != status_sha256 or transition['snapshot_sha256'] != status_sha256
            or overlap['snapshot_sha256'] != status_sha256 or transition['overlap_sha256'] != overlap_sha256
            or transition['cohort'] != name or overlap['cohort'] != name
            or policy['source_revision'] != entry['source_pin']
            or policy['job_definitions_sha256'] != entry['job_definitions_sha256']
            or policy['host'] != entry['capture_host']):
        raise ValueError('owner or proof pins changed')
    if not PendingHolds(status['cohorts']).get(name):
        raise ValueError('original held-cohort boundary changed')
    if entry.get('started') or entry.get('settled') or entry.get('launches') or entry.get('adopt_process'):
        raise ValueError('cohort is no longer an unstarted reservation')
    if transition != Prepare(status_path,status_sha256,overlap_path,overlap_sha256,
                             evidence_path,evidence_sha256,name):
        raise ValueError('transition evidence or overlap proof changed')
    verified_bindings = transition.get('independently_verified_case_bindings', {})
    proof = {item['identity']:item for item in overlap['cases']}
    requested = {item['job']:item for item in transition['jobs']}
    if set(requested) != set(policy['jobs']):
        raise ValueError('original runnable capture set is not fully covered')
    for job, ids in policy['jobs'].items():
        row = requested[job]
        if sorted(row['cases']) != ids or row['attempted']:
            raise ValueError('original batch roster or attempt changed')
        if (set(row['exact_evidence_cases']) != set(ids)
                or not set(ids).issubset(verified_bindings)
                or any(not proof[i]['semantic_fresh_in_registered_scope'] for i in ids)):
            return dict(status='held',reason='whole runnable cohort includes unbound or previously exposed controls',
                        capture_authorized=False)
    if (status_path.parent/'Stop.json').exists() or status.get('adopted_supervisors'):
        return dict(status='held',reason='owner stop or live supervisor present',capture_authorized=False)
    for cohort in status['cohorts']:
        if cohort.get('historical'):
            continue
        root = Path(cohort['run'])
        if (root/'CataloguePause.json').is_file():
            return dict(status='held',reason='catalogue pause present',capture_authorized=False)
        pauses = root/'State/pauses.json'
        if pauses.is_file() and 'authoring-solidworks' in json.loads(pauses.read_bytes()).get('pools', {}):
            return dict(status='held',reason='native pool paused',capture_authorized=False)
        with sqlite3.connect((root/'Store/ledger.sqlite3').resolve(strict=True).as_uri()+'?mode=ro',uri=True) as db:
            if db.execute('SELECT 1 FROM attempts WHERE ended IS NULL LIMIT 1').fetchone():
                return dict(status='held',reason='controller attempt active',capture_authorized=False)
    marker = directory/'PolicyPin.json'
    ledger = directory/'Allowance.sqlite3'
    if not marker.is_file() or not ledger.is_file() or marker.is_symlink() or ledger.is_symlink():
        raise ValueError('bound allowance ledger missing; owner recovery required')
    if Read(marker) != dict(policy_sha256=policy_sha256):
        raise ValueError('bound allowance marker changed')
    allowance = HeldCohortAllowance(policy_path,policy_sha256,directory)
    try:
        run = allowance._check()
        if len(policy['jobs']) == 0:
            raise ValueError('empty capture roster')
        allowance.db.execute('BEGIN IMMEDIATE')
        try:
            if allowance.db.execute('SELECT 1 FROM charges LIMIT 1').fetchone():
                raise ValueError('existing charge requires owner recovery')
            total = sum(len(ids) for ids in policy['jobs'].values())
            if total > policy['case_budget']:
                raise ValueError('whole cohort exceeds fixed case allowance')
            with sqlite3.connect((run/'Store/ledger.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
                for job in policy['jobs']:
                    row = db.execute('SELECT state,attempts,definition FROM jobs WHERE id=?',(job,)).fetchone()
                    if row is None or json.loads(row[2]).get('max_attempts') != 1:
                        raise ValueError('original controller lacks one-attempt fence')
                    if row[:2] != ('waiting_application',0) or db.execute('SELECT 1 FROM attempts WHERE job_id=? LIMIT 1',(job,)).fetchone():
                        raise ValueError('original job was attempted or no longer waiting')
            Read(status_path,status_sha256)
            Read(deployment_path,deployment_sha256)
            if sha256(guard.read_bytes()).hexdigest() != guard_sha256:
                raise ValueError('owner guard changed before precharge')
            if (status_path.parent/'Stop.json').exists():
                raise ValueError('owner stop appeared')
            allowance.db.executemany('INSERT INTO charges VALUES (?,?,?,NULL)',
                [(job,len(ids),'started') for job,ids in policy['jobs'].items()])
            allowance.db.execute('COMMIT')
        except BaseException:
            if allowance.db.in_transaction:
                allowance.db.execute('ROLLBACK')
            raise
    finally:
        allowance.close()
    return dict(status='precharged_for_existing_guarded_launch',cases=total,
                capture_authorized=False,requires='existing supervisor launch gates')
