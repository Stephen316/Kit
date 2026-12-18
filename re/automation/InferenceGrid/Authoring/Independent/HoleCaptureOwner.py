# SPDX-License-Identifier: MIT
"""Hold the shared capture owner through native execution and sealing."""
from contextlib import closing
from pathlib import Path
import sqlite3

from OperationFields import Require
from ProgressCapture import Read,ValidReport
from Records import digest


def Capture(owner,profile,prepared,scope,charge,sources=None):
    with owner.Locked(scope):
        role=charge["role"]
        request=prepared["requests"][role]
        case=request["case"]
        folder=scope["output"]/role
        claim=scope["claims"]/(digest(case)+".json")
        admission=dict(case=case,normalized=case,request=request,revision=prepared["revision"],
                       host_sha256=scope["settings"]["host_sha256"])
        Require(charge["status"]=="charged" and request==charge["request"] and
                Path(charge["folder"])==folder and folder.resolve(strict=True)==folder,
                "charged hole request changed")
        ledger=owner.LedgerPath(scope)
        Require(ledger.resolve(strict=True)==ledger,"qualification reservation changed")
        with closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db:
            used=(owner.LoadRows(db,prepared,scope,profile) if sources is None
                  else owner.Rows(db,profile,prepared,scope,sources))
            Require([r for r in used if used[r][0]=="charged"]==[role],"hole charge is not outstanding")
        def Check():
            owner.Check(profile,prepared,scope)
            Require(Read(claim,charge["claim_sha256"])==dict(admission,folder=str(folder))
                    and Read(folder/"Admission.json")==admission,"hole admission changed")
        Check()
        for name in ("Native","Report.json"):
            path=folder/name
            Require(not path.exists() and not path.is_symlink(),"hole capture already attempted")
        from CaptureTools.Catalogue.SolidWorks.RunSolidBatch import RunSolidBatch
        reports=RunSolidBatch([case],folder/"Native",scope["native"],Revision=prepared["revision"],WaitCheck=Check)
        Check()
        report,=reports
        ValidReport(report,folder,case)
        Require(report["measurements"]["configured_case"]==case
                and report["measurements"]["exact_application_build"]==prepared["build"],"qualification native report differs")
        owner.WriteNew(folder/"Report.json",report)
