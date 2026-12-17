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
                                 min(2,profile["capture_budget"]),ledger.check_owner)


def RunPairs(spec,batch,registry):
    from contextlib import closing
    import sqlite3
    import subprocess
    from ExtrusionReservations import ExtrusionReservations
    from IngestExtrusion import Ingest
    from QualifyExtrusion import QualifyCases
    from DispatchExtrusion import Dispatch
    profile=spec["extrusion_owner"]
    directory=Path(spec["extrusion_intents"])
    for recipe,receipt in batch["extrusions"]["intents"].items():
        if receipt["status"]!="reserved_inactive":
            continue
        try:
            budget=profile["capture_budget"]
            if type(budget) is not int or budget<0:
                raise ValueError("explicit nonnegative capture budget required")
            path,pin=Path(receipt["path"]),receipt["sha256"]
            with closing(ExtrusionReservations(directory/"Reservations.sqlite3",registry)) as ledger:
                CheckPlans(profile,path,pin,batch["capture_root"],ledger,receipt)
                replay=receipt["plan_replay"]
                if budget:
                    receipt["dispatch"]=Dispatch(profile,path,pin,replay["path"],replay["sha256"],ledger.check_owner)
                evidence=Ingest(path,pin,profile["config"],profile["sha256"],replay=replay,
                                check_owner=ledger.check_owner)
                for index,case in enumerate(evidence):
                    ledger.admit(pin,index,set(case["tokens"]))
                receipt["validation"]=QualifyCases(path,pin,evidence,ledger.check_owner)
        except (ValueError,TypeError,KeyError,RuntimeError,OSError,sqlite3.Error,subprocess.SubprocessError) as exc:
            receipt["validation"]=dict(status="held",reason=str(exc)[:240])
