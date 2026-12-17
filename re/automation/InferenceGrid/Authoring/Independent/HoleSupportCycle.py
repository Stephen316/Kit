# SPDX-License-Identifier: MIT
"""Supervise one guarded hole support capture or evidence step per invocation."""
import json
import sqlite3
import subprocess
from contextlib import closing
from hashlib import sha256
from os import fsync
from pathlib import Path

from HoleSupportLearning import PrepareTrainingLedger, FreezeTraining, Validate, ROLES
import HoleSupportOwner as Owner
from OperationFields import Require
from ProgressCapture import Read,ValidReport
from Records import canonical,digest


ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError)


def WriteOnce(path,value):
    path=Path(path).absolute();Require(not path.is_symlink(),"redirected qualification evidence")
    raw=canonical(value).encode("utf-8")
    try:
        with path.open("xb") as stream:
            stream.write(raw);stream.flush();fsync(stream.fileno())
    except FileExistsError:
        Require(path.resolve(strict=True)==path and path.read_bytes()==raw,"qualification evidence changed")
    return sha256(raw).hexdigest()


def State(profile,prepared,scope):
    path=Owner.LedgerPath(scope);Require(path.resolve(strict=True)==path,"qualification reservation missing")
    with Owner.Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        Owner.Check(profile,prepared,scope)
        return Owner.LoadRows(db,prepared,scope,profile)


def Receipts(prepared,scope,used,roles):
    rows=Owner.Plan(prepared["plan"],prepared["plan_sha256"]);result={}
    for role in roles:
        Require(role in used and used[role][0]=="complete","qualification role is incomplete")
        folder=scope["output"]/role;claim=scope["claims"]/(rows[role]["case_sha256"]+".json")
        Owner.CheckFile(claim);Owner.CheckFile(folder/"Report.json")
        result[role]=dict(folder=str(folder),claim_sha256=used[role][1],report_sha256=used[role][2])
    return result


def Training(profile,prepared,scope,used):
    output=scope["output"];marker=output/"HoleSupportTrainingAttempt.json";ledger_path=output/"HoleSupportTrainingExposure.json";model_path=output/"HoleSupportTrainingModel.json"
    receipts=Receipts(prepared,scope,used,ROLES[:2]);host=scope["settings"]["host_sha256"]
    args=(prepared["plan"],prepared["plan_sha256"],receipts,host,scope["root"],scope["claims"],scope["store"])
    if not model_path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted training freeze requires owner recovery")
        WriteOnce(marker,dict(plan_sha256=prepared["plan_sha256"],receipts=receipts))
        ledger=PrepareTrainingLedger(*args);ledger_pin=WriteOnce(ledger_path,ledger["ledger"])
        Require(ledger_pin==ledger["sha256"],"training exposure ledger serialization differs")
        descriptor=dict(path=str(ledger_path),sha256=ledger_pin)
        model=FreezeTraining(*args,descriptor);model_file_pin=WriteOnce(model_path,model)
    else:
        Owner.CheckFile(marker);Owner.CheckFile(ledger_path);Owner.CheckFile(model_path)
        Require(Read(marker)==dict(plan_sha256=prepared["plan_sha256"],receipts=receipts),"training attempt changed")
        ledger_pin=sha256(ledger_path.read_bytes()).hexdigest();descriptor=dict(path=str(ledger_path),sha256=ledger_pin)
        model=FreezeTraining(*args,descriptor);model_file_pin=sha256(model_path.read_bytes()).hexdigest()
        Require(Read(model_path,model_file_pin)==model,"frozen training model changed")
    return dict(model=model,path=str(model_path),file_sha256=model_file_pin,ledger=descriptor)


def Qualification(profile,prepared,scope,used,trained):
    output=scope["output"];marker=output/"HoleSupportValidationAttempt.json";proof_path=output/"HoleSupportQualification.json"
    receipts=Receipts(prepared,scope,used,ROLES[2:]);host=scope["settings"]["host_sha256"]
    marker_value=dict(plan_sha256=prepared["plan_sha256"],model_sha256=trained["model"]["sha256"],receipts=receipts)
    if not proof_path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted validation requires owner recovery")
        WriteOnce(marker,marker_value)
    else:
        Owner.CheckFile(marker);Owner.CheckFile(proof_path);Require(Read(marker)==marker_value,"validation attempt changed")
    proof=Validate(prepared["plan"],prepared["plan_sha256"],trained["model"]["frozen"],trained["model"]["sha256"],
                   receipts,host,scope["root"],scope["claims"],scope["store"],trained["ledger"])
    pin=WriteOnce(proof_path,proof)
    return dict(status="qualified_candidate",proof_sha256=pin,proof_path=str(proof_path),publication=False,capture_authorized=False)


def CaptureOne(profile,prepared,scope,role,trained):
    model_path=None if trained is None else trained["path"];model_pin=None if trained is None else trained["file_sha256"]
    charge=Owner.Charge(profile,prepared,role,model_path,model_pin)
    Require(charge["status"]=="charged","qualification role was not newly charged")
    folder=Path(charge["folder"]);Owner.Check(profile,prepared,scope)
    from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
    def Check():Owner.Check(profile,prepared,scope)
    reports=RunSolidBatch([charge["request"]["case"]],folder/"Native",scope["native"],
                          Revision=prepared["revision"],WaitCheck=Check)
    Check();Require(len(reports)==1,"qualification batch returned an unexpected roster")
    report=reports[0];ValidReport(report,folder,charge["request"]["case"])
    Require(report["measurements"]["configured_case"]==charge["request"]["case"]
            and report["measurements"]["exact_application_build"]==prepared["build"],"qualification native report differs")
    Owner.WriteNew(folder/"Report.json",report);completed=Owner.Complete(profile,prepared,role)
    return dict(status="progress",stage="captured",role=role,receipt=completed["receipt"],capture_authorized=False)


def Run(profile,prepared):
    if profile.get("automatic") is not True or profile.get("capture_budget")==0:
        return dict(status="held",reason="qualification capture disabled",capture_authorized=False)
    try:
        return Cycle(profile,prepared)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False)


def Cycle(profile,prepared):
    scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope)
    Require(scope["settings"].get("hole_support_qualification_capture_authorized") is True,
            "qualification capture is not explicitly enabled by the pinned owner")
    path=Owner.LedgerPath(scope)
    if not path.exists():Owner.Reserve(profile,prepared)
    plan_path=scope["output"]/"HoleSupportPrepared.json";WriteOnce(plan_path,prepared)
    used=State(profile,prepared,scope)
    charged=[role for role in ROLES if role in used and used[role][0]=="charged"]
    if charged:
        Require(len(charged)==1 and (scope["output"]/charged[0]/"Report.json").exists(),
                "interrupted charged capture requires owner recovery")
        completed=Owner.Complete(profile,prepared,charged[0])
        return dict(status="progress",stage="recovered_report",role=charged[0],receipt=completed["receipt"],capture_authorized=False)
    if len(used)>=prepared["budget"] and len(used)<len(ROLES):
        return dict(status="held",reason="qualification fixed allowance exhausted",capture_authorized=False)
    trained=None
    if all(role in used for role in ROLES[:2]):trained=Training(profile,prepared,scope,used)
    if all(role in used for role in ROLES):return Qualification(profile,prepared,scope,used,trained)
    Require(len(used)<prepared["budget"],"qualification fixed allowance exhausted")
    role=ROLES[len(used)]
    if role in ROLES[2:]:Require(trained is not None,"qualification training is not frozen")
    return CaptureOne(profile,prepared,scope,role,trained)
