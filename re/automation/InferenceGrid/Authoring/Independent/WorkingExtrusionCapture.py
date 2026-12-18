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


def ReplayPlans(profile,path,pin,capture):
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
    return dict(status=proof["status"],path=str(proof_path),sha256=proof_pin,
                                guard_revision=proof["guard_revision"],capture_revision=proof["capture_revision"])


def CheckPlans(profile,path,pin,capture,ledger,receipt):
    proof=receipt["plan_replay"]=ReplayPlans(profile,path,pin,capture)
    receipt["admission"]=Prepare(path,pin,Path(proof["path"]),proof["sha256"],profile["config"],profile["sha256"],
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
                qualification=QualifyCases(path,pin,evidence,ledger.check_owner)
                qualification["plan_replay"]=replay
                receipt["validation"]=qualification
                PublishAndApply(spec,batch,recipe,ledger,path,pin,receipt)
        except (ValueError,TypeError,KeyError,RuntimeError,OSError,sqlite3.Error,subprocess.SubprocessError) as exc:
            receipt["validation"]=dict(status="held",reason=str(exc)[:240])


def PublishAndApply(spec,batch,recipe,ledger,path,pin,receipt):
    from PublishExtrusion import Publish,Consume
    from ProjectExtrusion import Project
    reader=spec["working_reader"]
    profile=spec["extrusion_owner"]
    args=(ledger,reader,profile["config"],profile["sha256"])
    publication=Publish(path,pin,receipt["validation"],*args,path.parent/(pin+".qualified.json"))
    receipt["publication"]=publication
    bound=(publication["path"],publication["sha256"],path,pin,*args)
    measured={s for r in receipt["validation"]["evidence"] for s in r["matches"]}
    sources={f["source"]:f["working_path"] for f in batch["experiments"][recipe]["findings"]}
    for source,source_path in sources.items():
        targets=batch["extrusions"]["targets"].get(source,[])
        for target in targets:
            if target.get("candidate")!=recipe:
                continue
            try:
                if sha256(Path(source_path).read_bytes()).hexdigest()!=source:
                    raise ValueError("working source changed")
                if source in measured:
                    target["measured"]=Consume(*bound,source_path,batch["extrusions"]["build"])
                else:
                    target["projection"]=Project(*bound,source_path,source,target["owner"])
            except (ValueError,KeyError,TypeError,OSError) as exc:
                target["projection_hold"]=str(exc)[:200]
