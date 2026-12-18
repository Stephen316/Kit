# SPDX-License-Identifier: MIT
"""Run at most one guarded hole termination capture per invocation."""
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

import HoleTerminationOwner as Owner
from HoleDepthCycle import WriteOnce
from OperationFields import Require
from ProgressCapture import Read,ValidReport

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError)


def State(profile,prepared,scope,sources):
    path=Owner.LedgerPath(scope);Require(path.resolve(strict=True)==path,"termination reservation missing")
    with Owner.Locked(scope),closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        Owner.Check(profile,prepared,scope)
        return Owner.Rows(db,profile,prepared,scope,sources)


def Qualification(profile,prepared,scope,sources,used):
    marker=scope["output"]/"HoleTerminationValidationAttempt.json";path=scope["output"]/"HoleTerminationQualification.json"
    stamp=dict(plan_sha256=prepared["plan_sha256"],training_sha256=prepared["plan"]["training_sha256"],
               receipts={r:dict(claim_sha256=used[r][1],report_sha256=used[r][2]) for r in Owner.ROLES})
    if not path.exists():
        Require(not marker.exists() and not marker.is_symlink(),"interrupted termination validation requires owner recovery")
        WriteOnce(marker,stamp)
    else:
        Owner.CheckFile(marker);Owner.CheckFile(path);Require(Read(marker)==stamp,"termination validation attempt changed")
    evidence=Owner.Evidence(profile,prepared,sources);proof=evidence["proof"]
    Require(proof.get("status")=="qualified_candidate" and proof.get("plan_sha256")==prepared["plan_sha256"]
            and proof.get("program_sha256")==prepared["plan"]["program_sha256"] and proof.get("publication") is False
            and proof.get("native_acceptance")=="not_established","termination validation did not qualify")
    pin=WriteOnce(path,evidence)
    return dict(status="qualified_candidate",proof_path=str(path),proof_sha256=pin,publication=False,capture_authorized=False)


def Run(profile,prepared,sources):
    if profile.get("automatic") is not True or profile.get("capture_budget")==0:
        return dict(status="held",reason="termination qualification disabled",capture_authorized=False)
    try:
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Owner.Pin(s) for s in sources),"invalid termination working sources")
        scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope)
        Require(scope["settings"].get("hole_termination_qualification_capture_authorized") is True,"termination capture not explicitly enabled")
        ledger=Owner.LedgerPath(scope);manifest=scope["output"]/"HoleTerminationPrepared.json"
        if ledger.exists():
            Owner.CheckFile(manifest);Require(Read(manifest)==dict(prepared=prepared,sources=sources),"termination frozen manifest differs")
        else:
            Require(not manifest.exists() and not manifest.is_symlink(),"termination manifest exists without allowance")
            Owner.Reserve(profile,prepared,sources)
        used=State(profile,prepared,scope,sources)
        charged=[r for r in Owner.ROLES if r in used and used[r][0]=="charged"]
        if charged:
            Require(len(charged)==1 and (scope["output"]/charged[0]/"Report.json").exists(),"interrupted termination charge requires owner recovery")
            done=Owner.Complete(profile,prepared,sources,charged[0])
            return dict(status="progress",stage="recovered_report",role=charged[0],receipt=done["receipt"],capture_authorized=False)
        if all(r in used for r in Owner.ROLES):return Qualification(profile,prepared,scope,sources,used)
        Require(len(used)<prepared["budget"],"termination qualification fixed allowance exhausted")
        role=Owner.ROLES[len(used)];charge=Owner.Charge(profile,prepared,sources,role)
        Require(charge["status"]=="charged","termination role was not newly charged")
        folder=Path(charge["folder"]);Owner.Check(profile,prepared,scope)
        from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
        def Check():Owner.Check(profile,prepared,scope)
        reports=RunSolidBatch([charge["request"]["case"]],folder/"Native",scope["native"],Revision=prepared["revision"],WaitCheck=Check)
        Check();Require(len(reports)==1,"termination batch returned an unexpected roster")
        report=reports[0];ValidReport(report,folder,charge["request"]["case"])
        Owner.WriteNew(folder/"Report.json",report);done=Owner.Complete(profile,prepared,sources,role)
        return dict(status="progress",stage="captured",role=role,receipt=done["receipt"],capture_authorized=False)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False)
