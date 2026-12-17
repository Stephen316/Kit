# SPDX-License-Identifier: MIT
"""Bind measured cut owners to exact parked prediction controls, without qualification."""
import json
import math
import sys
from hashlib import sha256
from pathlib import Path

from CaseEvidence import CaseEvidence
from ClassifyCompletedOverlap import Classify
from CutControlAliases import Tokens
from EvidenceRefill import Plan
from ProgressCapture import Read, Worktree
from Records import digest
from ReplayRetained import Candidates, SourceKey


def Produce(status_path, status_sha256, challenge_path, challenge_sha256,
            overlap_path, overlap_sha256, working_reader, cohort_name):
    status_path = Path(status_path).resolve(strict=True)
    state = Read(status_path,status_sha256)
    challenge = Read(Path(challenge_path).resolve(strict=True),challenge_sha256)
    overlap = Read(Path(overlap_path).resolve(strict=True),overlap_sha256)
    if (challenge['snapshot'] != status_sha256 or overlap['snapshot_sha256'] != status_sha256
            or overlap['cohort'] != cohort_name or challenge['capture_revision'] != state['source_pin']):
        raise ValueError('owner snapshot or capture revision changed')
    reader = Path(working_reader['root']).resolve(strict=True)
    Worktree(reader,working_reader['revision'])
    if sha256((reader/'re/automation/Corpus.json').read_bytes()).hexdigest()!=working_reader['manifest_sha256']:
        raise ValueError('working reader manifest changed')
    sys.path.insert(0,str(reader/'src'))
    import convert
    if not Path(convert.__file__).resolve(strict=True).is_relative_to(reader/'src'):
        raise ValueError('wrong working reader already loaded')
    if overlap != Classify(status_path,status_sha256,cohort_name):
        raise ValueError('completed-overlap proof changed')
    from ReaderEvidence import reader_evidence
    from CutTermination import decode
    from VerifyCuts import check
    proposal = challenge['experiments']['P04']
    if (proposal['contract'] != 'conditional-cut' or proposal['registry_admission'] is not False
            or proposal['capture_authorized'] is not False):
        raise ValueError('conditional cut proposal is not held')
    groups,_,pins = Candidates(state,None)
    candidates = [row for group in groups.values() for row in group if list(SourceKey(row))==proposal['source']]
    if len(candidates)!=1:
        raise ValueError('retained owner capture is unavailable or ambiguous')
    retained = CaseEvidence(candidates[0])
    observations = check(retained)
    obs = {v['source']:v for v in observations}
    if len(obs)!=len(observations):
        raise ValueError('duplicate native measured sources')
    entries = [e for e in state['cohorts'] if e['name']==cohort_name]
    if len(entries)!=1:
        raise ValueError('held cohort not unique')
    entry, = entries
    parked = proposal['parked_discovery'][cohort_name]
    if (parked['plan_sha256'] != entry['hashes']['AuthoringPlan.json']
            or parked['capture_authorized'] is not False or cohort_name not in state['retained_feature_holds']):
        raise ValueError('held cohort plan changed')
    plan = Plan(entry)
    known = {c['identity']:c for c in overlap['cases']}
    bindings = {}
    checked_files = {}
    for test in parked['tests']:
        finding = test['finding']
        source = finding['source']
        raw = Path(finding['working_path']).read_bytes()
        measured = proposal['working_matches'].get(source)
        verified = obs.get(source)
        if (sha256(raw).hexdigest()!=source or measured is None or verified is None
                or measured != verified or digest(next(s['native'] for s in retained['samples'] if s['source']==source)) != measured['native']
                or finding['reader_revision'] != working_reader['revision']
                or finding['object_id'] != measured['owner'] or measured['end_condition'] != 0
                or test['checkpoint'] != measured['checkpoint']):
            raise ValueError('working owner lacks exact native measurement')
        documents = []
        for doc_path in (Path(challenge_path).resolve(strict=True).parent/'Output').glob('*/document.json'):
            document_raw = doc_path.read_bytes()
            if sha256(document_raw).hexdigest() != finding['document']:
                continue
            receipt_path = doc_path.parent/'receipt.json'
            receipt = Read(receipt_path.resolve(strict=True))
            if (receipt.get('strict') is not True or receipt.get('sha256') != source
                    or receipt.get('document') != finding['document']
                    or receipt.get('revision') != working_reader['revision']):
                raise ValueError('working reader receipt does not bind source and document')
            saved_document = json.loads(document_raw)
            if saved_document['source']['sha256'] != source:
                raise ValueError('working document source changed')
            unresolved = {(row['path'],row['reason']) for row in reader_evidence(saved_document)['unresolved']}
            if not finding['evidence'] or any((row['path'],row['reason']) not in unresolved for row in finding['evidence']):
                raise ValueError('working finding is not in the pinned unresolved document')
            documents.append((doc_path,receipt_path,sha256(receipt_path.read_bytes()).hexdigest()))
        if len(documents)!=1:
            raise ValueError('pinned working document is unavailable or ambiguous')
        checked_files[str(Path(finding['working_path']).resolve(strict=True))] = source
        checked_files[str(documents[0][0])] = finding['document']
        checked_files[str(documents[0][1])] = documents[0][2]
        decoded = decode(raw)
        if any(decoded[k] != measured[k] for k in decoded):
            raise ValueError('working cut owner differs from measured replay')
        document = convert.open_document(raw,source_format='solidworks.sldprt',strict=True,
                                         include_brep=False,include_tessellation=False)
        owners = [f for f in document.feature_timeline if f.id == finding['owner']
                  and f.attributes.get('native_object_id') == finding['object_id']]
        if len(owners)!=1 or any(owners[0].attributes.get(k)!=v for k,v in finding['feature'].items()):
            raise ValueError('working feature ownership or signature changed')
        pair = test['cases']
        if len(pair)!=2:
            raise ValueError('conditional experiment requires a pair')
        items = []
        for item in pair:
            identity = item['identity']
            if identity not in plan['samples'] or item['selection'] != plan['samples'][identity]:
                raise ValueError('parked case is not the original plan sample')
            if identity not in known or not known[identity]['semantic_fresh_in_registered_scope']:
                raise ValueError('parked case overlaps prior native evidence')
            case = item['selection']['case']
            if (case['recipe']!='P04' or case['options']['termination']!='blind'
                    or case['parameters']['cut_depth_mm']/1000 != measured['depth_m']):
                raise ValueError('parked case does not represent the measured cut')
            prediction = dict(blind_depth_m=measured['depth_m'],
                              edited_depth_m=(case['parameters']['depth_mm']+case['parameters']['cut_depth_mm'])/2000,
                              through_all_depth_m=None)
            if item['prediction']!=prediction or not math.isfinite(prediction['edited_depth_m']):
                raise ValueError('proposed case prediction changed')
            items.append((identity,case,prediction))
        left,right = items
        a,b = left[1],right[1]
        if (a['options'] != b['options'] or a['parameters'].keys()!=b['parameters'].keys()
                or {k for k in a['parameters'] if a['parameters'][k]!=b['parameters'][k]} != {'depth_mm'}
                or not Tokens(a).isdisjoint(Tokens(b))
                or any(x[1]['parameters']['cut_depth_mm']>=x[1]['parameters']['depth_mm'] for x in items)):
            raise ValueError('controls are not a fresh distinguishing pair')
        for identity,case,prediction in items:
            if identity in bindings:
                raise ValueError('ambiguous case binding')
            bindings[identity] = dict(case_digest=digest(case),paired_case=right[0] if identity==left[0] else left[0],
                finding_source=source,owner=finding['owner'],object_id=finding['object_id'],
                checkpoint=measured['checkpoint'],native_sha256=measured['native'],
                document_sha256=finding['document'], reader_receipt_sha256=documents[0][2],prediction=prediction,
                status='measured_owner_prediction',qualification='not_established')
    if (Read(status_path,status_sha256)!=state or Read(Path(challenge_path).resolve(strict=True),challenge_sha256)!=challenge
            or any(sha256(Path(path).read_bytes()).hexdigest()!=pin for path,pin in checked_files.items())):
        raise ValueError('binding inputs changed')
    if Candidates(state,None)[2] != pins:
        raise ValueError('retained capture reports changed')
    Worktree(reader,working_reader['revision'])
    return dict(status='bound_predictions' if bindings else 'held',cohort=cohort_name,
                snapshot_sha256=status_sha256,challenge_sha256=challenge_sha256,overlap_sha256=overlap_sha256,
                reader_digest=digest(working_reader),plan_sha256=entry['hashes']['AuthoringPlan.json'],
                independently_verified_case_bindings=bindings,capture_authorized=False,
                qualification='not_established',native_acceptance='not_established')


def BindTransition(status_path, status_sha256, challenge_path, challenge_sha256,
                   overlap_path, overlap_sha256, evidence_path, evidence_sha256,
                   working_reader, cohort_name):
    from PrepareHeldTransition import Prepare
    challenge = Read(Path(challenge_path).resolve(strict=True),challenge_sha256)
    evidence = Read(Path(evidence_path).resolve(strict=True),evidence_sha256)
    if evidence != challenge['experiments']['P04']['parked_discovery'][cohort_name]:
        raise ValueError('parked evidence differs from the pinned working proposal')
    bound = Produce(status_path,status_sha256,challenge_path,challenge_sha256,
                    overlap_path,overlap_sha256,working_reader,cohort_name)
    transition = Prepare(status_path,status_sha256,overlap_path,overlap_sha256,
                         evidence_path,evidence_sha256,cohort_name)
    matches = bound['independently_verified_case_bindings']
    if set(matches) != set(transition['exact_case_evidence']):
        raise ValueError('transition and measured case bindings differ')
    return dict(transition,independently_verified_case_bindings=matches,
                case_binding_sha256=digest(bound),challenge_sha256=challenge_sha256,
                working_reader_digest=digest(working_reader))
