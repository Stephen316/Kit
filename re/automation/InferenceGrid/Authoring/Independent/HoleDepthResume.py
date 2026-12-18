# SPDX-License-Identifier: MIT
"""Discover an existing hole support plan without resetting its owner allowance."""
import json
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

from HoleDepthOwner import ROLES,Plan
import HoleDepthOwner as Owner
from OperationFields import Require
from ProgressCapture import Read


ERRORS=(ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error,subprocess.SubprocessError)


def Pin(value):
    return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)


def Discover(profile,store_path,sources,revision,baseline,snapshot,build):
    if profile is None:
        return dict(status="absent",capture_authorized=False)
    try:
        Require(isinstance(profile,dict),"invalid qualification profile")
        budget=profile.get("capture_budget")
        Require(type(budget) is int and 0<=budget<=4,"invalid qualification budget")
        if budget==0:
            config=Path(profile["config"]).absolute();Read(config,profile["sha256"])
            claims=(config.parent/"ProgressCapture").absolute();output=Path(profile["directory"]).absolute()
            Require(claims.resolve(strict=True)==claims and output.resolve(strict=True)==output,"qualification owner paths changed")
            ledger=claims/"HoleDepthOwner.sqlite3";prepared_path=output/"HoleDepthPrepared.json"
            Require(not ledger.is_symlink() and not prepared_path.is_symlink(),"redirected qualification reservation")
            if not ledger.exists() and not prepared_path.exists():
                return dict(status="absent",capture_authorized=False)
            return dict(status="held",reason="qualification owner is inactive; existing reservations must not be reset",capture_authorized=False)
        Require(isinstance(sources,list) and sources and all(Pin(s) for s in sources)
                and len(set(sources))==len(sources),"invalid working source roster")
        config=Path(profile["config"]).absolute();settings=Read(config,profile["sha256"])
        claims=(config.parent/"ProgressCapture").absolute();output=Path(profile["directory"]).absolute()
        Require(claims.resolve(strict=True)==claims and output.resolve(strict=True)==output,"qualification owner paths changed")
        ledger=claims/"HoleDepthOwner.sqlite3";prepared_path=output/"HoleDepthPrepared.json"
        Require(not ledger.is_symlink() and not prepared_path.is_symlink(),"redirected qualification reservation")
        if not ledger.exists():
            Require(not prepared_path.exists(),"qualification plan exists without its owner ledger")
            return dict(status="absent",capture_authorized=False)
        Require(prepared_path.exists(),"qualification allowance exists without its frozen plan")
        manifest=Read(prepared_path);Require(isinstance(manifest,dict) and set(manifest)=={"prepared","sources"} and manifest["sources"]==sources,"frozen working sources changed")
        prepared=manifest["prepared"];plan=prepared["plan"];pin=prepared["plan_sha256"]
        Require(Owner.Prepare(plan,pin,budget)==prepared and plan["source_revision"]==revision
                and plan["baseline"]==baseline and plan["snapshot"]==snapshot and plan["build"]==build,
                "frozen qualification scope changed")
        profile=dict(profile);store=Path(store_path).absolute()
        if "store_path" in profile:Require(Path(profile["store_path"]).absolute()==store,"qualification exposure store differs")
        profile["store_path"]=str(store);scope=Owner.Scope(profile,prepared);Owner.Check(profile,prepared,scope)
        Require(scope["settings"]==settings and Owner.LedgerPath(scope)==ledger,"qualification owner config changed")
        with Owner.Locked(scope),closing(sqlite3.connect(ledger.as_uri()+"?mode=ro",uri=True)) as db, \
             closing(sqlite3.connect(scope["store"].as_uri()+"?mode=ro",uri=True,isolation_level=None)) as exposures:
            Owner.Check(profile,prepared,scope);used=Owner.LoadRows(db,prepared,scope,profile)
            exposure_version=exposures.execute("PRAGMA data_version").fetchone()
            rows=Plan(plan,pin);exposed={r[0] for r in exposures.execute("SELECT DISTINCT token FROM exposure")}
            reserved=set().union(*(set(rows[r]["tokens"]) for r in ROLES[2:]))
            Require(reserved.isdisjoint(exposed),"reserved qualification validation was exposed")
            owned={rows[r]["case_sha256"]+".json" for r in used}
            pending=set().union(*(set(rows[r]["tokens"]) for r in ROLES if r not in used))
            Require(pending.isdisjoint(exposed),"pending qualification controls were exposed")
            Owner.CheckConflicts(scope,pending,owned)
            for role,(state,claim_pin,report_pin) in used.items():
                row=rows[role];path=claims/(row["case_sha256"]+".json");folder=output/role
                Require(path.exists() and folder.exists(),"charged qualification claim is incomplete")
                claim=Read(path,claim_pin if state=="complete" else None)
                Require(claim.get("normalized")==row["case"] and claim.get("request")==prepared["requests"][role]
                        and claim.get("revision")==revision and claim.get("host_sha256")==settings["host_sha256"]
                        and Path(claim["folder"])==folder and Read(folder/"Admission.json")=={k:v for k,v in claim.items() if k!="folder"},
                        "frozen qualification claim changed")
            Require(exposures.execute("PRAGMA data_version").fetchone()==exposure_version,"qualification exposure changed during discovery")
            Owner.Check(profile,prepared,scope)
        Require(Read(prepared_path)==manifest,"frozen qualification plan changed")
        challenge=dict(status="prepared",plan=plan,sha256=pin,sources=sources,capture_authorized=False)
        return dict(status="resumed",challenge=challenge,charged=[r for r in ROLES if r in used],capture_authorized=False)
    except ERRORS as error:
        return dict(status="held",reason=str(error)[:300],capture_authorized=False)
