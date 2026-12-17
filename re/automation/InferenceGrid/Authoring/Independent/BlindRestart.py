# SPDX-License-Identifier: MIT
"""Recover an existing blind control freeze and its charged owner requests."""
import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from BlindCaptureRequests import Pin, Prepare
from OperationFields import ReadBytes, Require
from ProgressCapture import CaseKey, Read, ValidReport
from Records import digest
from ReplayRetained import SourceKey


def Discover(profile, snapshot, source_row):
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    directory = Path(profile["directory"]).absolute()
    Require(directory.resolve(strict=True) == directory, "redirected blind owner directory")
    config = Path(profile["config"]).absolute()
    settings = Read(config, profile["sha256"])
    claims_directory = config.parent / "ProgressCapture"
    Require(not claims_directory.exists() or claims_directory.resolve(strict=True) == claims_directory,
            "redirected owner claims")
    found = []
    all_claims = []
    if claims_directory.exists():
        for path in sorted(claims_directory.glob("*.json")):
            claim = Read(path)
            all_claims.append((path,claim))
            folder = Path(claim["folder"])
            if folder.is_relative_to(directory):
                found.append((path,claim))
    manifest = directory / "Frozen.json"
    ledger = directory / "BlindDispatch.sqlite3"
    if not manifest.exists():
        Require(not found and not ledger.exists(), "existing blind work lost its freeze")
        return dict(status="absent", capture_authorized=False)
    frozen = Read(manifest)
    pin = frozen["freeze_sha256"]
    Require(Pin(pin) and digest({k:v for k,v in frozen.items() if k != "freeze_sha256"}) == pin
            and frozen["source"] == list(SourceKey(source_row)) and frozen["source_case_sha256"] == digest(source_row[2])
            and frozen["source_plan_sha256"] == sha256(ReadBytes(source_row[0] / "AuthoringPlan.json")).hexdigest(),
            "frozen source changed")
    found = [(path,claim) for path,claim in all_claims
             if Path(claim["folder"]).is_relative_to(directory)
             or claim.get("request", {}).get("discriminator", "").startswith("frozen blind depth " + pin + " ")]
    current_budget = profile["capture_budget"]
    Require(type(current_budget) is int and 0 <= current_budget <= 4, "invalid budget")
    allowance = None
    rows = []
    if ledger.exists():
        Require(ledger.resolve(strict=True) == ledger, "redirected dispatch ledger")
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
            item = db.execute("SELECT body FROM allowance WHERE id=1").fetchone()
            Require(item is not None, "missing fixed allowance")
            allowance = json.loads(item[0])
            rows = db.execute("SELECT role,slot,request,state,report FROM calls ORDER BY role,slot").fetchall()
        fixed_budget = allowance["budget"]
        Require(type(fixed_budget) is int and 0 < fixed_budget <= 4 and len(rows) <= fixed_budget
                and current_budget in (0,fixed_budget), "fixed allowance changed")
    else:
        Require(not found, "owner claims lack a dispatch ledger")
        fixed_budget = current_budget
    prepared = Prepare(frozen,pin,snapshot,fixed_budget)
    if allowance is not None:
        Require(allowance == dict(version=1, freeze=pin, revision=prepared["revision"], build=prepared["build"],
                snapshot=snapshot, config=str(config), config_sha256=profile["sha256"],
                capture_root=str(Path(settings["capture_root"]).absolute()), host=str(Path(settings["host"]).absolute()),
                host_sha256=settings["host_sha256"], budget=fixed_budget,
                requests_sha256=digest(prepared["requests"])), "fixed allowance or owner pins changed")
    rowmap = {}
    for role, slot, request_pin, state, report_pin in rows:
        Require(role in ("training", "validation") and slot in (0,1) and (role,slot) not in rowmap
                and state in ("charged", "complete") and request_pin == digest(prepared["requests"][role][slot])
                and ((state == "charged" and report_pin is None) or (state == "complete" and Pin(report_pin))),
                "invalid charged control")
        rowmap[(role,slot)] = (state,report_pin)
    matched = set()
    for path,claim in found:
        request = claim["request"]
        matches = [(role,i) for role in ("training","validation") for i,r in enumerate(prepared["requests"][role]) if r == request]
        Require(len(matches) == 1, "owner claim is not a frozen request")
        role,index = matches[0]
        Require((role,index) not in matched and (role,index) in rowmap, "owner claim lacks unique charge")
        matched.add((role,index))
        normalized = ValidateSolid(request["case"])
        folder = directory / role / str(index)
        identity = sha256(json.dumps(CaseKey(normalized),sort_keys=True).encode()).hexdigest()
        Require(path.name == identity + ".json" and Path(claim["folder"]) == folder
                and claim["case"] == request["case"] and claim["normalized"] == normalized
                and claim["revision"] == frozen["revision"] and claim["host_sha256"] == settings["host_sha256"],
                "owner claim changed")
        state, report_pin = rowmap[(role,index)]
        admission = folder / "Admission.json"
        if not admission.exists() and state == "charged":
            continue
        Require(Read(admission) == {k:v for k,v in claim.items() if k != "folder"}, "owner admission changed")
        if state == "complete":
            ValidReport(Read(folder / "Report.json",report_pin),folder,normalized)
    Require(all(state != "complete" or key in matched for key,(state,_) in rowmap.items()), "completed control lacks owner claim")
    interrupted = [dict(role=role,slot=slot) for (role,slot),(state,_) in rowmap.items() if state == "charged"]
    return dict(status="held" if interrupted or current_budget == 0 else "recovered", prepared=prepared,
                claims=len(found), charged=len(rows), interrupted=interrupted, inactive=current_budget == 0,
                capture_authorized=False)
