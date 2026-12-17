# SPDX-License-Identifier: MIT
"""Classify parked cases against prior verified native capture receipts."""
import json
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

from CaseEvidence import CaseEvidence, CaseToken
from CutControlAliases import Tokens
from EvidenceRefill import Plan
from ReplayRetained import SourceKey


def Classify(status_path, status_sha256, cohort_name):
    path = Path(status_path).resolve(strict=True)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != status_sha256:
        raise ValueError('supervisor snapshot changed')
    state = json.loads(raw)
    entries = state['cohorts']
    indexes = [i for i,e in enumerate(entries) if e['name'] == cohort_name]
    if len(indexes) != 1:
        raise ValueError('unknown or ambiguous cohort')
    index, = indexes
    target = Plan(entries[index])
    cases = {}
    token_index = defaultdict(set)
    for identity, sample in target['samples'].items():
        if sample['application'] != 'solidworks':
            continue
        tokens = Tokens(sample['case'])
        cases[identity] = dict(feature=sample['feature'], case_token=CaseToken(sample['case']),
                               tokens=tokens, planned_exact=False, planned_partial=False,
                               verified_exact=[], verified_partial=[], owner_claim_exact=[],
                               owner_claim_partial=[], evidence_errors=[])
        for token in tokens:
            token_index[token].add(identity)
    pinned = {}
    checked = 0
    for position, entry in enumerate(entries):
        if position == index:
            continue
        plan = Plan(entry)
        result_path = Path(entry['run'])/'CatalogueResult.json'
        result = None
        if result_path.exists():
            data = result_path.read_bytes()
            pinned[str(result_path)] = sha256(data).hexdigest()
            result = json.loads(data)
            if result['plan_sha256'] != plan['inputs_sha256']:
                raise ValueError('result and original plan differ')
        for identity,sample in plan['samples'].items():
            if sample['application'] != 'solidworks':
                continue
            tokens = Tokens(sample['case'])
            targets = set().union(*(token_index.get(t,set()) for t in tokens))
            if not targets:
                continue
            exact = CaseToken(sample['case'])
            for key in targets:
                cases[key]['planned_exact' if cases[key]['case_token']==exact else 'planned_partial'] = True
            history = result and result['samples'].get(identity)
            jobs = history and history.get('jobs',[])
            capture = jobs and jobs[0]
            if not capture or capture.get('kind') != 'capture.catalogue.solidworks.batch' or capture.get('state') != 'completed':
                continue
            row = (Path(entry['run']),identity,sample,history)
            try:
                proof = CaseEvidence(row)
                checked += 1
                evidence = dict(source=list(SourceKey(row)), checkpoint=proof['samples'][0]['checkpoint'],
                                archive_count=len(proof['samples']))
                for key in targets:
                    kind = 'verified_exact' if cases[key]['case_token']==exact else 'verified_partial'
                    cases[key][kind].append(evidence)
            except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
                for key in targets:
                    cases[key]['evidence_errors'].append(dict(run=entry['name'], identity=identity, reason=str(exc)[:240]))
    claim_paths = sorted((path.parent/'ProgressCapture').glob('*.json'))
    claim_pins = {}
    for claim_path in claim_paths:
        data = claim_path.read_bytes()
        claim_pins[str(claim_path)] = sha256(data).hexdigest()
        claim = json.loads(data)
        tokens = Tokens(claim['normalized'])
        targets = set().union(*(token_index.get(t,set()) for t in tokens))
        exact = CaseToken(claim['normalized'])
        for key in targets:
            kind = 'owner_claim_exact' if cases[key]['case_token']==exact else 'owner_claim_partial'
            cases[key][kind].append(dict(claim=str(claim_path),sha256=claim_pins[str(claim_path)]))
    by_feature = defaultdict(Counter)
    output = []
    for identity, case in sorted(cases.items()):
        counter = by_feature[case['feature']]
        counter['cases'] += 1
        fresh = not any(case[k] for k in ('planned_exact','planned_partial','owner_claim_exact','owner_claim_partial','evidence_errors'))
        counter['semantic_fresh_in_registered_scope'] += fresh
        for key in ('planned_exact','planned_partial','verified_exact','verified_partial','owner_claim_exact','owner_claim_partial','evidence_errors'):
            counter[key] += bool(case[key])
        output.append(dict(identity=identity, semantic_fresh_in_registered_scope=fresh, **{k:v for k,v in case.items() if k != 'tokens'}))
    if (path.read_bytes() != raw or any(sha256(Path(p).read_bytes()).hexdigest()!=pin for p,pin in pinned.items())
            or {str(p) for p in (path.parent/'ProgressCapture').glob('*.json')} != set(claim_pins)
            or any(sha256(Path(p).read_bytes()).hexdigest()!=pin for p,pin in claim_pins.items())):
        raise ValueError('supervisor or completed result changed')
    for entry in entries:
        Plan(entry)
    return dict(status='evidence_only', cohort=cohort_name, snapshot_sha256=status_sha256,
                supervisor_hold_preserved=state.get('retained_feature_holds', {}).get(cohort_name, []),
                prior_result_pins=pinned, owner_claim_pins=claim_pins, validated_completed_controls=checked,
                features={k:dict(v) for k,v in sorted(by_feature.items())}, cases=output,
                limitations=['only other registered catalogue cohorts and current owner claims are searched',
                             'owner claim collisions require separate completed-evidence validation',
                             'planned matches are not proof of completed capture',
                             'failed evidence verification leaves the corresponding match unresolved'],
                capture_authorized=False)
