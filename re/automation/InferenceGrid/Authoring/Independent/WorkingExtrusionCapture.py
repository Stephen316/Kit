# SPDX-License-Identifier: MIT
"""Reproduce the exact reservation in both checkouts before native admission."""
from hashlib import sha256
import json
from pathlib import Path
from PrepareExtrusionCapture import ChallengeBytes, Prepare
from ProgressCapture import Read
from ReconcileCapturePins import Reconcile


def SaveProof(directory, raw):
    pin=sha256(raw).hexdigest()
    path=directory/(pin+".json")
    try:
        with path.open("xb") as stream:
            stream.write(raw)
    except FileExistsError:
        pass
    if path.is_symlink() or path.read_bytes()!=raw:
        raise ValueError("changed capture plan evidence")
    return path,pin


def CheckPlans(profile,path,pin,capture,ledger,receipt):
    intent=Read(path,pin)
    folder=path.parent/"Replay"
    if folder.resolve()!=folder:
        raise ValueError("redirected plan replay")
    folder.mkdir(exist_ok=True)
    challenge,challenge_pin=SaveProof(folder,ChallengeBytes(intent))
    config=profile["config"]
    config_pin=profile["sha256"]
    proof=Reconcile(challenge,challenge_pin,capture,config,config_pin,path,pin)
    proof_path,proof_pin=SaveProof(folder,json.dumps(proof,sort_keys=True,allow_nan=False).encode())
    receipt["plan_replay"]=dict(status=proof["status"],path=str(proof_path),sha256=proof_pin,
                                guard_revision=proof["guard_revision"],capture_revision=proof["capture_revision"])
    receipt["admission"]=Prepare(path,pin,proof_path,proof_pin,config,config_pin,
                                 profile["capture_budget"],ledger.check_owner)
