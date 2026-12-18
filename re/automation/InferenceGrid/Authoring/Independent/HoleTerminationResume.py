# SPDX-License-Identifier: MIT
"""Discover frozen termination qualification claims without selecting a new plan."""
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

import HoleTerminationOwner as Owner
from OperationFields import Require
from ProgressCapture import Read,ValidReport
from CaptureTools.Catalogue.SolidWorks.CheckSolidReads import CheckSolidReads

ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError)

def Discover(profile,store_path,sources,revision,baseline,snapshot,build):
    if profile is None:return dict(status="absent",capture_authorized=False)
    try:
        Require(isinstance(profile,dict),"invalid termination profile")
        budget=profile.get("capture_budget");Require(type(budget) is int and 0<=budget<=2,"invalid termination budget")
        if budget==0:return dict(status="held",reason="termination owner inactive; allowance must not be reset",capture_authorized=False)
        Require(isinstance(sources,list) and sources and len(set(sources))==len(sources) and all(Owner.Pin(s) for s in sources),"invalid working source roster")
        config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
        claims=(config.parent/"ProgressCapture").absolute();output=Path(profile["directory"]).absolute()
        Require(claims.resolve(strict=True)==claims and output.resolve(strict=True)==output,"termination owner directories changed")
        ledger=claims/"HoleTerminationOwner.sqlite3";manifest_path=output/"HoleTerminationPrepared.json"
        Require(not ledger.is_symlink() and not manifest_path.is_symlink(),"redirected termination reservation")
        if not ledger.exists():
            Require(not manifest_path.exists(),"termination manifest exists without allowance")
            for path in claims.glob("*.json"):
                Require(path.resolve(strict=True)==path,"redirected termination claim");Owner.CheckFile(path)
                Require(b'hole-termination:' not in path.read_bytes(),"termination claim exists without allowance")
            return dict(status="absent",capture_authorized=False)
        Require(manifest_path.exists(),"termination allowance lacks frozen manifest")
        manifest=Read(manifest_path);Require(isinstance(manifest,dict) and set(manifest)=={"prepared","sources"} and manifest["sources"]==sources,"termination working source roster changed")
        prepared=manifest["prepared"];plan=prepared["plan"];training=prepared["training"];pin=prepared["plan_sha256"]
        Require(Owner.Prepare(plan,pin,training,budget)==prepared and plan["source_revision"]==revision
                and plan["baseline"]==baseline and plan["snapshot"]==snapshot and plan["build"]==build,"termination frozen scope changed")
        profile=dict(profile);store=Path(store_path).absolute()
        if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"termination exposure store differs")
        profile["store_path"]=str(store);scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope);Owner.Training(profile,prepared,scope)
        Require(scope["settings"]==settings and Owner.LedgerPath(scope)==ledger,"termination owner scope changed")
        with Owner.Locked(scope),closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db,              closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as exposures:
            Owner.Check(profile,prepared,scope);used=Owner.Rows(db,profile,prepared,scope,sources)
            version=exposures.execute("PRAGMA data_version").fetchone();rows={r["role"]:r for r in plan["cases"]}
            exposed={r[0] for r in exposures.execute("SELECT DISTINCT token FROM exposure")}
            reserved=set().union(*(set(row["tokens"]) for row in rows.values()))
            Require(reserved.isdisjoint(exposed),"termination validation controls exposed")
            owned={rows[r]["case_sha256"]+".json" for r in used};pending=set().union(*(set(rows[r]["tokens"]) for r in Owner.ROLES if r not in used))
            Owner.Conflicts(scope,pending,owned)
            for role,(state,claim_pin,report_pin) in used.items():
                row=rows[role];path=claims/(row["case_sha256"]+".json");folder=output/role
                Require(path.exists() and folder.exists(),"charged termination claim is incomplete")
                claim=Read(path,claim_pin if state=="complete" else None)
                Require(claim.get("normalized")==row["case"] and claim.get("request")==prepared["requests"][role]
                        and claim.get("revision")==revision and claim.get("host_sha256")==settings["host_sha256"]
                        and Path(claim["folder"])==folder and Read(folder/"Admission.json")=={k:v for k,v in claim.items() if k!="folder"},"frozen termination claim changed")
                if state=="complete":
                    report=Read(folder/"Report.json",report_pin);ValidReport(report,folder,row["case"])
                    Require(report["measurements"]["configured_case"]==row["case"] and report["measurements"]["exact_application_build"]==build,"termination report scope changed")
                    CheckSolidReads(row["case"],report["measurements"]["observations"])
            Require(exposures.execute("PRAGMA data_version").fetchone()==version,"termination exposure changed")
            Owner.Check(profile,prepared,scope)
        Require(Read(manifest_path)==manifest,"termination frozen manifest changed")
        return dict(status="resumed",challenge=dict(status="prepared",plan=plan,sha256=pin,training=training,sources=sources,capture_authorized=False),
                    charged=[r for r in Owner.ROLES if r in used],capture_authorized=False)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False)
