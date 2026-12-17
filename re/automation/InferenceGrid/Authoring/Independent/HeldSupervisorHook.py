# SPDX-License-Identifier: MIT
"""Opt-in supervisor hook for a fenced held-cohort controller overlay."""
import json
import sqlite3
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT/'re/automation'),str(HERE.parent),str(HERE)]

from EvidenceRefill import PendingHolds
from HeldCaptureFence import CheckBacking, Installed
from ProgressCapture import Read, Worktree
from BindMeasuredHeldCases import BindTransition


def Eligible(entry, state, deployment, guard, dispatch_pid=None):
    """Return an overlay command only for an owner-bound, fully fenced batch set."""
    settings = deployment.get('held_recovery_overlay')
    if not isinstance(settings,dict):
        return None
    if entry['name'] != settings.get('cohort'):
        return None
    root = Path(settings['controller_root']).resolve(strict=True)
    native = Path(entry['source_root']).resolve(strict=True)
    guard = Path(guard).resolve(strict=True)
    if (sha256((guard/'GuardCombined.py').read_bytes()).hexdigest() != settings['guard_sha256']
            or str(native) != settings['native_root'] or entry['source_pin'] != settings['native_revision']
            or state['source_pin'] != entry['source_pin']):
        raise ValueError('owner guard or native source binding changed')
    Worktree(native,entry['source_pin'])
    Worktree(root,settings['controller_revision'])
    frozen_path = Path(settings['status_path']).resolve(strict=True)
    if frozen_path.parent != guard:
        raise ValueError('frozen owner snapshot must retain the guard claim boundary')
    frozen = Read(frozen_path,settings['status_sha256'])
    previous = [e for e in frozen['cohorts'] if e['name']==entry['name']]
    if len(previous)!=1 or previous[0]['hashes']!=entry['hashes'] or previous[0]['job_definitions_sha256']!=entry['job_definitions_sha256']:
        raise ValueError('original held cohort changed')
    if not PendingHolds(frozen['cohorts']).get(entry['name']):
        raise ValueError('original hold not established')
    reader = settings['working_reader']
    reader_root = Path(reader['root']).resolve(strict=True)
    Worktree(reader_root,reader['revision'])
    if sha256((reader_root/'re/automation/Corpus.json').read_bytes()).hexdigest() != reader['manifest_sha256']:
        raise ValueError('working reader manifest changed')
    sys.path.insert(0,str(reader_root/'src'))
    import convert
    if not Path(convert.__file__).resolve(strict=True).is_relative_to(reader_root/'src'):
        raise ValueError('working reader was not isolated')
    overlap = Read(Path(settings['overlap_path']).resolve(strict=True),settings['overlap_sha256'])
    transition = Read(Path(settings['transition_path']).resolve(strict=True),settings['transition_sha256'])
    if (transition != BindTransition(frozen_path,settings['status_sha256'],settings['challenge_path'],
                                            settings['challenge_sha256'],settings['overlap_path'],
                                            settings['overlap_sha256'],settings['evidence_path'],
                                            settings['evidence_sha256'],reader,entry['name'])
            or transition['snapshot_sha256'] != settings['status_sha256']
            or transition['overlap_sha256'] != settings['overlap_sha256']):
        raise ValueError('held evidence changed')
    # The current transition producer does not yet attest independent case bindings.
    verified = transition.get('independently_verified_case_bindings',{})
    by_job = {j['job']:j for j in transition['jobs']}
    by_case = {c['identity']:c for c in overlap['cases']}
    jobs = settings['jobs']
    if not isinstance(jobs,list) or not jobs or len(jobs)!=len(set(jobs)):
        raise ValueError('invalid overlay job set')
    for job in jobs:
        batch = by_job[job]
        if (batch['attempted'] or set(batch['exact_evidence_cases'])!=set(batch['cases'])
                or not set(batch['cases']).issubset(verified)
                or any(not by_case[c]['semantic_fresh_in_registered_scope'] for c in batch['cases'])):
            raise ValueError('batch lacks independent evidence or contains aliases')
    store = Path(entry['run']).resolve(strict=True)/'Store'
    with sqlite3.connect((store/'ledger.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory = sqlite3.Row
        ledger = SimpleNamespace(db=db)
        if not Installed(ledger):
            raise ValueError('upgraded controller claim fence is not installed')
        CheckBacking(ledger)
        rows = db.execute('SELECT job_id,policy_sha256 FROM held_capture_jobs').fetchall()
        if {r['job_id'] for r in rows} != set(jobs) or any(r['policy_sha256']!=settings['policy_sha256'] for r in rows):
            raise ValueError('installed claim fence differs from owner admission')
        if db.execute('SELECT 1 FROM attempts WHERE ended IS NULL LIMIT 1').fetchone():
            raise ValueError('controller still owns a live attempt')
    if dispatch_pid is None:
        if entry.get('started') or entry.get('settled') or entry.get('launches') or entry.get('adopt_process'):
            raise ValueError('held cohort is no longer an unstarted reservation')
    elif (entry.get('settled') or not entry.get('started') or entry.get('adopt_process')
            or len(entry.get('launches',[])) != 1 or entry['launches'][0].get('pid') != dispatch_pid):
        raise ValueError('overlay is not the first owned supervisor dispatch')
    if (guard/'Stop.json').exists():
        raise ValueError('operator stop present')
    Worktree(native,entry['source_pin'])
    Worktree(root,settings['controller_revision'])
    return [sys.executable,'-B',str(root/'re/automation/InferenceGrid/Authoring/Independent/SupervisorFenceOverlay.py'),
            '--guard',str(guard),'--cohort',entry['name']]


def main():
    payload = json.load(sys.stdin)
    command = Eligible(payload['entry'],payload['state'],payload['deployment'],Path(payload['guard']))
    print(json.dumps(dict(command=command)))


if __name__ == '__main__':
    main()
