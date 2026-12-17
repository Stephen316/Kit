# SPDX-License-Identifier: MIT
"""Prepare guarded ProgressCapture requests for a reserved extrusion pair."""
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

from CaseEvidence import ControlTokens
from ProgressCapture import CaseKey, Guard, Read, ValidateRequest, Worktree
from Records import digest


def ChallengeBytes(intent):
    batch = dict(capture_revision=intent["pins"]["capture_revision"],
                 experiments={intent["recipe"]: dict(cases=intent["cases"])})
    return json.dumps(batch,sort_keys=True,allow_nan=False,separators=(",",":")).encode()


def Prepare(intent_path, intent_sha256, proof_path, proof_sha256, config_path, config_sha256,
            remaining_slots, check_owner):
    intent = Read(Path(intent_path).resolve(strict=True), intent_sha256)
    proof = Read(Path(proof_path).resolve(strict=True), proof_sha256)
    config = Path(config_path).resolve(strict=True)
    settings = Read(config, config_sha256)
    if (type(remaining_slots) is not int or remaining_slots not in (0, 1, 2)
            or not callable(check_owner) or len(intent['cases']) != 2
            or intent['model_sha256'] != digest(intent['model'])):
        raise ValueError('invalid reservation or remaining capture allowance')
    if (proof['status'] != 'plan_compatible' or proof['intent_sha256'] != intent_sha256
            or proof['config_sha256'] != config_sha256
            or proof['challenge_sha256'] != intent['source_pins'].get('challenge', sha256(ChallengeBytes(intent)).hexdigest())
            or proof['guard_revision'] != intent['pins']['capture_revision']
            or proof['capture_revision'] != settings['capture_revision']
            or Path(proof['capture_root']).resolve(strict=True) != Path(settings['capture_root']).resolve(strict=True)
            or proof['replay_revision_argument'] != proof['guard_revision']):
        raise ValueError('capture plan compatibility proof does not match intent')
    expected = [(c['identity'], c['capture_plan_digest']) for c in intent['cases']]
    actual = [(c['identity'], c['expected']) for c in proof['cases']]
    if (actual != expected or any(not c['compatible'] or c['guard'] != c['expected']
                                  or c['capture'] != c['expected'] for c in proof['cases'])):
        raise ValueError('capture case replay mismatch')
    Worktree(proof['guard_root'], proof['guard_revision'])
    Worktree(proof['capture_root'], proof['capture_revision'])
    host = Path(settings['host']).resolve(strict=True)
    host_settings = Read(host, settings['host_sha256'])
    if host_settings['verification_mode'] != 'fresh_process' or not host_settings.get('desktop_workers'):
        raise ValueError('capture host is not an independent desktop oracle')
    requests = []
    missing = 0
    for item in intent['cases']:
        case = item['selection']['case']
        tokens = ControlTokens(case)
        if tokens != set(item['tokens']):
            raise ValueError('frozen control tokens changed')
        check_owner(intent_sha256, tokens)
        options = case.get('options', {})
        allowed = {'direction'} if case['recipe'] == 'extrude-offset-start' else set()
        original = dict(recipe=case['recipe'], parameters=case['parameters'])
        if allowed:
            original['options'] = {k:v for k,v in options.items() if k in allowed}
        request = dict(case=original, snapshot=intent['pins']['snapshot'],
                       discriminator='Verify frozen extrusion dimensions '+intent_sha256)
        _, feature = ValidateRequest(request)
        normalized = json.loads(subprocess.check_output([sys.executable, '-I', '-B', '-c',
            'import json,sys;sys.path.insert(0,sys.argv[1]);from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid;print(json.dumps(ValidateSolid(json.load(sys.stdin))))',
            str(Path(proof['capture_root'])/'re/automation')], input=json.dumps(original).encode(), timeout=60))
        if normalized != {k:v for k,v in case.items() if k != 'id'}:
            raise ValueError('capture normalization differs from frozen case')
        identity = sha256(json.dumps(CaseKey(normalized), sort_keys=True).encode()).hexdigest()
        claim_path = config.parent/'ProgressCapture'/(identity+'.json')
        existing = claim_path.exists()
        if existing:
            claim = Read(claim_path)
            if (claim['request'] != request or claim['normalized'] != normalized
                    or claim['revision'] != settings['capture_revision']
                    or claim['host_sha256'] != settings['host_sha256']):
                raise ValueError('native owner claim conflicts with frozen reservation')
        else:
            missing += 1
        state = Guard(config, intent['pins']['snapshot'], feature, case['recipe'])
        if (state['source_pin'] != proof['guard_revision'] or
                Path(state['source_root']).resolve(strict=True) != Path(proof['guard_root']).resolve(strict=True)):
            raise ValueError('guard capture source differs from proof')
        requests.append(dict(request=request, existing_claim=existing, identity=identity, feature=feature))
    if missing > remaining_slots:
        raise ValueError('insufficient remaining capture allowance')
    Read(config, config_sha256)
    Read(host, settings['host_sha256'])
    Read(Path(intent_path).resolve(strict=True), intent_sha256)
    Read(Path(proof_path).resolve(strict=True), proof_sha256)
    for item, planned in zip(intent['cases'], requests, strict=True):
        check_owner(intent_sha256, set(item['tokens']))
        Guard(config, intent['pins']['snapshot'], planned['feature'], item['selection']['case']['recipe'])
    Worktree(proof['guard_root'], proof['guard_revision'])
    Worktree(proof['capture_root'], proof['capture_revision'])
    return dict(status='prepared_inactive', requests=requests, remaining_slots=remaining_slots,
                new_claims=missing, capture_authorized=False)
