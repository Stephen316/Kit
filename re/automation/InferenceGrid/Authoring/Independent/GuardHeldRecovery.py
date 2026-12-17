# SPDX-License-Identifier: MIT
"""Read-only supervisor entry for a proposed held-cohort batch charge."""
import json
import sqlite3
from hashlib import sha256
from pathlib import Path

from ClassifyCompletedOverlap import Classify
from EvidenceRefill import PendingHolds, Plan
from ProgressCapture import Read, Worktree


def Check(status_path, status_sha256, transition_path, transition_sha256, overlap_path, overlap_sha256,
          policy_path, policy_sha256, guard_path, guard_sha256, job):
    status_path = Path(status_path).resolve(strict=True)
    status = Read(status_path, status_sha256)
    transition = Read(Path(transition_path).resolve(strict=True), transition_sha256)
    overlap = Read(Path(overlap_path).resolve(strict=True), overlap_sha256)
    policy = Read(Path(policy_path).resolve(strict=True), policy_sha256)
    guard_path = Path(guard_path).resolve(strict=True)
    if guard_path != status_path.parent/'GuardCombined.py' or sha256(guard_path.read_bytes()).hexdigest() != guard_sha256:
        raise ValueError('supervisor guard changed')
    name = policy['cohort']
    if overlap != Classify(status_path,status_sha256,name):
        raise ValueError('completed-overlap proof is stale or changed')
    selected = [e for e in status['cohorts'] if e['name']==name]
    if len(selected) != 1:
        raise ValueError('unknown owner cohort')
    entry, = selected
    if (transition['cohort'] != name or overlap['cohort'] != name
            or transition['snapshot_sha256'] != status_sha256 or overlap['snapshot_sha256'] != status_sha256
            or transition['overlap_sha256'] != overlap_sha256 or policy['status_sha256'] != status_sha256
            or transition['source_revision'] != entry['source_pin'] or policy['source_revision'] != entry['source_pin']
            or transition['job_definitions_sha256'] != entry['job_definitions_sha256']
            or policy['job_definitions_sha256'] != entry['job_definitions_sha256']
            or transition['host_sha256'] != entry['capture_host']['sha256']
            or policy['host'] != entry['capture_host']):
        raise ValueError('owner, proof or source pin changed')
    Worktree(entry['source_root'],entry['source_pin'])
    run = Path(entry['run']).resolve(strict=True)
    if Path(policy['run']).resolve(strict=True) != run:
        raise ValueError('allowance belongs to another original run')
    for filename,pin in entry['hashes'].items():
        if sha256((run/filename).read_bytes()).hexdigest() != pin or policy['hashes'].get(filename) != pin:
            raise ValueError('sealed owner input changed')
    Read(Path(entry['capture_host']['path']).resolve(strict=True),entry['capture_host']['sha256'])
    plan = Plan(entry)
    candidates = [j for j in transition['jobs'] if j['job']==job]
    if len(candidates) != 1 or job not in policy['jobs']:
        raise ValueError('job is outside the original reservation')
    candidate, = candidates
    ids = candidate['cases']
    if sorted(ids) != policy['jobs'][job] or any(i not in plan['samples'] for i in ids):
        raise ValueError('original batch roster changed')
    proof_cases = {c['identity']:c for c in overlap['cases']}
    if any(i not in proof_cases for i in ids):
        raise ValueError('overlap proof is incomplete')
    blockers = []
    held = PendingHolds(status['cohorts']).get(name, [])
    if held or status.get('retained_feature_holds', {}).get(name):
        blockers.append('supervisor still parks this cohort')
    aliased = sorted(i for i in ids if not proof_cases[i]['semantic_fresh_in_registered_scope'])
    if aliased:
        blockers.append('batch contains cases with prior aliases or unresolved evidence')
    if set(candidate['exact_evidence_cases']) != set(ids):
        blockers.append('batch lacks exact unresolved-evidence mapping for every case')
    owner_binding = status.get('held_recovery_allowance', {}).get(name)
    directory = Path(policy['allowance_directory']).absolute()
    if directory.resolve(strict=True) != directory:
        raise ValueError('allowance directory redirected')
    expected_binding = dict(policy_sha256=policy_sha256, directory=str(directory),guard_sha256=guard_sha256)
    if owner_binding != expected_binding:
        blockers.append('current owner state does not bind this fixed allowance and guard')
    marker, ledger = directory/'PolicyPin.json', directory/'Allowance.sqlite3'
    if marker.is_symlink() or ledger.is_symlink() or Read(marker) != dict(policy_sha256=policy_sha256):
        raise ValueError('allowance marker changed')
    with sqlite3.connect(ledger.resolve(strict=True).as_uri()+'?mode=ro',uri=True) as db:
        charged = db.execute('SELECT COALESCE(SUM(cases),0) FROM charges').fetchone()[0]
        prior = db.execute('SELECT state FROM charges WHERE job=?',(job,)).fetchone()
    if prior:
        blockers.append('batch has an existing allowance charge')
    if charged + len(ids) > policy['case_budget']:
        blockers.append('cumulative case allowance is insufficient')
    if (status_path.parent/'Stop.json').exists():
        blockers.append('operator stop is present')
    if status.get('adopted_supervisors'):
        blockers.append('supervisor ownership remains active')
    for cohort in status['cohorts']:
        if cohort.get('historical'):
            continue
        root = Path(cohort['run'])
        if (root/'CataloguePause.json').is_file():
            blockers.append('catalogue pause is present')
        pauses = root/'State/pauses.json'
        if pauses.is_file() and 'authoring-solidworks' in json.loads(pauses.read_bytes()).get('pools', {}):
            blockers.append('native capture pool is paused')
        live = root/'Store/ledger.sqlite3'
        with sqlite3.connect(live.resolve(strict=True).as_uri()+'?mode=ro',uri=True) as db:
            if db.execute('SELECT 1 FROM attempts WHERE ended IS NULL LIMIT 1').fetchone():
                blockers.append('a controller attempt is active')
    blockers.append('existing supervisor has no verified held-cohort admission entry')
    blockers.append('live native custody and memory admission require the supervisor')
    if Read(status_path,status_sha256) != status or sha256(guard_path.read_bytes()).hexdigest() != guard_sha256:
        raise ValueError('owner state or guard changed during inspection')
    return dict(status='held',cohort=name,job=job,case_count=len(ids),aliased_cases=aliased,
                policy_sha256=policy_sha256,charged_cases=charged,case_budget=policy['case_budget'],
                blockers=sorted(set(blockers)),capture_authorized=False,precharge_authorized=False)
