# SPDX-License-Identifier: MIT
"""Recover the original native pair for a fitted rule without selecting by outcome."""
from hashlib import sha256
import json
from pathlib import Path
from OperationFields import Require
from ProgressCapture import CaseKey, Read, ValidReport
from SelectComparisons import Resolve


def RequestKey(rule,recipe="fillet-constant"):
    if recipe=="revolve-midplane":
        return "Verify frozen sweep binding across independent angle and profile edits " + rule
    return "Verify frozen fillet radius binding and copies across edits and variants " + rule


def Reservations(config, pins, recipe="fillet-constant"):
    found=set()
    for path in sorted((config.parent/"ProgressCapture").glob("*.json")):
        claim=Read(path)
        request=claim.get("request",{})
        if request.get("discriminator")!=RequestKey(pins["rule"],recipe) or request.get("snapshot")!=pins["snapshot"]:
            continue
        folder=Path(claim["folder"])
        Require(folder.name in ("0","1") and folder.is_absolute() and folder.resolve(strict=True)==folder,
                "invalid qualification claim location")
        frozen=Read(folder.parent/"Frozen.json")
        Require(frozen["pins"]==pins and len(frozen["cases"])==2,"qualification scope changed")
        found.add(folder.parent)
    Require(len(found)<=1,"multiple prior qualification reservations")
    return next(iter(found),None)


def Reuse(config, profile, settings, folder, request, case):
    identity=sha256(json.dumps(CaseKey(case),sort_keys=True).encode()).hexdigest()
    path=config.parent/"ProgressCapture"/(identity+".json")
    claim=Read(path)
    Require(claim["request"]==request and Path(claim["folder"])==folder and
            claim["revision"]==settings["capture_revision"] and claim["normalized"]==case,
            "reserved capture claim changed")
    report=Read(folder/"Report.json")
    pins={a["sha256"] for a in report["archives"]}
    evidence=Resolve(path,claim,profile,request["snapshot"],settings,pins)
    Require(evidence and Read(folder/"Report.json",evidence["sha256"])==report,"reserved report changed")
    return ValidReport(report,folder,case)
