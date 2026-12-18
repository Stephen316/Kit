# SPDX-License-Identifier: MIT
"""Run at most one owner-guarded hole depth capture per invocation."""
import sqlite3
import subprocess
from contextlib import closing
from hashlib import sha256
from os import fsync
from pathlib import Path

import HoleDepthOwner as Owner
from OperationFields import Require
from ProgressCapture import Read,ValidReport
from Records import canonical


ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError)


def WriteOnce(path,value):
    path=Path(path).absolute();Require(not path.is_symlink(),"redirected depth evidence")
    raw=canonical(value).encode("utf-8")
    try:
        with path.open("xb") as stream:
            stream.write(raw);stream.flush();fsync(stream.fileno())
    except FileExistsError:
        Require(path.resolve(strict=True)==path and path.read_bytes()==raw,"depth evidence changed")
    return sha256(raw).hexdigest()


def State(profile,prepared,scope):
    path=Owner.LedgerPath(scope);Require(path.resolve(strict=True)==path,"depth reservation missing")
    with Owner.Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        Owner.Check(profile,prepared,scope)
        return Owner.LoadRows(db,prepared,scope,profile)


def Training(profile,prepared,scope,used):
    marker=scope["output"]/"HoleDepthTrainingAttempt.json";path=scope["output"]/"HoleDepthTrainingModel.json"
    stamp=dict(plan_sha256=prepared["plan_sha256"],receipts={r:dict(claim_sha256=used[r][1],report_sha256=used[r][2]) for r in Owner.ROLES[:2]})
    if not path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted depth training requires owner recovery")
        WriteOnce(marker,stamp)
    else:
        Owner.CheckFile(marker);Owner.CheckFile(path);Require(Read(marker)==stamp,"depth training attempt changed")
    model=Owner.Evidence(profile,prepared);frozen=model["frozen"]
    Require(frozen.get("status")=="training_candidate" and frozen.get("plan_sha256")==prepared["plan_sha256"]
            and frozen.get("publication") is False and frozen.get("native_acceptance")=="not_established","depth training model is not a candidate")
    pin=WriteOnce(path,model)
    return dict(model=model,path=str(path),file_sha256=pin)


def Qualification(profile,prepared,scope,used,trained):
    marker=scope["output"]/"HoleDepthValidationAttempt.json";path=scope["output"]/"HoleDepthQualification.json"
    stamp=dict(plan_sha256=prepared["plan_sha256"],model_sha256=trained["model"]["sha256"],
               receipts={r:dict(claim_sha256=used[r][1],report_sha256=used[r][2]) for r in Owner.ROLES[2:]})
    if not path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted depth validation requires owner recovery")
        WriteOnce(marker,stamp)
    else:
        Owner.CheckFile(marker);Owner.CheckFile(path);Require(Read(marker)==stamp,"depth validation attempt changed")
    proof=Owner.Evidence(profile,prepared,validate=True)
    Require(proof["frozen"]==trained["model"]["frozen"] and proof["sha256"]==trained["model"]["sha256"],"depth training model changed")
    validation=proof["validation"]
    Require(isinstance(validation,dict) and validation.get("status")=="qualified_candidate"
            and validation.get("plan_sha256")==prepared["plan_sha256"] and validation.get("model_sha256")==proof["sha256"]
            and validation.get("model")==proof["frozen"]["model"] and validation.get("publication") is False
            and validation.get("native_acceptance")=="not_established","depth validation did not qualify")
    pin=WriteOnce(path,proof)
    return dict(status="validated",proof_path=str(path),proof_sha256=pin,publication=False,capture_authorized=False)


def Run(profile,prepared,sources):
    if profile.get("automatic") is not True or profile.get("capture_budget")==0:
        return dict(status="held",reason="depth qualification disabled",capture_authorized=False)
    try:
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources)
                and all(isinstance(s,str) and len(s)==64 and all(c in '0123456789abcdef' for c in s) for s in sources),"invalid working source roster")
        scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope)
        Require(scope["settings"].get("hole_depth_qualification_capture_authorized") is True,"depth qualification capture is not explicitly enabled")
        ledger=Owner.LedgerPath(scope);manifest=scope["output"]/"HoleDepthPrepared.json"
        if ledger.exists():
            Require(manifest.exists(),"depth reservation lacks frozen manifest")
            Owner.CheckFile(manifest);Require(Read(manifest)==dict(prepared=prepared,sources=sources),"depth frozen manifest differs")
        else:
            Require(not manifest.exists() and not manifest.is_symlink(),"depth manifest exists without reservation")
            WriteOnce(manifest,dict(prepared=prepared,sources=sources));Owner.Reserve(profile,prepared)
        used=State(profile,prepared,scope)
        charged=[r for r in Owner.ROLES if r in used and used[r][0]=="charged"]
        if charged:
            Require(len(charged)==1 and (scope["output"]/charged[0]/"Report.json").exists(),"interrupted depth charge requires owner recovery")
            done=Owner.Complete(profile,prepared,charged[0])
            return dict(status="progress",stage="recovered_report",role=charged[0],receipt=done["receipt"],capture_authorized=False)
        trained=Training(profile,prepared,scope,used) if all(r in used for r in Owner.ROLES[:2]) else None
        if all(r in used for r in Owner.ROLES):return Qualification(profile,prepared,scope,used,trained)
        Require(len(used)<prepared["budget"],"depth qualification fixed allowance exhausted")
        role=Owner.ROLES[len(used)]
        charge=Owner.Charge(profile,prepared,role,None if trained is None else trained["path"],None if trained is None else trained["file_sha256"])
        Require(charge["status"]=="charged","depth role was not newly charged")
        folder=Path(charge["folder"]);Owner.Check(profile,prepared,scope)
        from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
        def Check():Owner.Check(profile,prepared,scope)
        reports=RunSolidBatch([charge["request"]["case"]],folder/"Native",scope["native"],Revision=prepared["revision"],WaitCheck=Check)
        Check();Require(len(reports)==1,"depth batch returned an unexpected roster")
        report=reports[0];ValidReport(report,folder,charge["request"]["case"])
        Owner.WriteNew(folder/"Report.json",report);done=Owner.Complete(profile,prepared,role)
        return dict(status="progress",stage="captured",role=role,receipt=done["receipt"],capture_authorized=False)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False)
