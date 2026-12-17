# SPDX-License-Identifier: MIT
"""Revalidate held working-cut bindings in a fresh reader process."""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT/'re/automation'),str(HERE.parent),str(HERE)]
from BindMeasuredHeldCases import BindTransition
from ProgressCapture import Read


def Run(request):
    challenge_path = Path(request['challenge']).resolve(strict=True)
    challenge = Read(challenge_path,request['challenge_sha256'])
    profile = request['cut_owner']
    config = Path(profile['config']).resolve(strict=True)
    Read(config,profile['sha256'])
    status = config.parent/'Status.json'
    snapshot = challenge['snapshot']
    Read(status,snapshot)
    cut = challenge.get('experiments',{}).get('P04',{})
    if cut.get('contract') != 'conditional-cut' or cut.get('capture_authorized') is not False:
        raise ValueError('challenge has no held conditional-cut proposal')
    transitions = cut.get('held_transitions',{})
    if not transitions:
        return dict(status='held',reason='no held cohort transition',cohorts={},capture_authorized=False)
    output = {}
    for cohort,previous in sorted(transitions.items()):
        if previous.get('status') != 'held' or previous.get('capture_authorized') is not False:
            raise ValueError('transition is not held')
        bound = BindTransition(status,snapshot,challenge_path,request['challenge_sha256'],
                               previous['overlap_path'],previous['overlap_sha256'],
                               previous['evidence_path'],previous['evidence_sha256'],request['reader'],cohort)
        augmented = {'independently_verified_case_bindings','case_binding_sha256','challenge_sha256','working_reader_digest'}
        original = {k:v for k,v in previous.items() if k not in ('overlap_path','evidence_path')}
        if {k:v for k,v in bound.items() if k not in augmented} != original:
            raise ValueError('held transition changed during binding')
        if (bound.get('status') != 'held' or bound.get('capture_authorized') is not False
                or any(row.get('qualification') != 'not_established'
                       for row in bound['independently_verified_case_bindings'].values())):
            raise ValueError('binding has an unexpected qualification or admission state')
        output[cohort] = bound
    if sha256(challenge_path.read_bytes()).hexdigest()!=request['challenge_sha256']:
        raise ValueError('challenge changed during binding')
    Read(config,profile['sha256'])
    Read(status,snapshot)
    return dict(status='held',reason='original batches require complete case evidence',cohorts=output,
                challenge_sha256=request['challenge_sha256'],capture_authorized=False,
                qualification='not_established',native_acceptance='not_established')


if __name__ == '__main__':
    print(json.dumps(Run(json.load(sys.stdin)),sort_keys=True,allow_nan=False))
