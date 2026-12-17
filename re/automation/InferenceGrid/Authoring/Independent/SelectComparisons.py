# SPDX-License-Identifier: MIT
"""Resolve comparisons from the native owner's case claims and process receipts."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from CaseEvidence import ControlTokens
from CompareWorkingRadius import CompareWorking
from ProgressCapture import CaseKey, Read, Write, ValidateRequest, ValidReport
from OperationFields import Require


def Pin(path):
    return sha256(path.read_bytes()).hexdigest()


def Resolve(path, claim, profile, snapshot, settings, targets):
    case=claim["normalized"]
    identity=sha256(json.dumps(CaseKey(case),sort_keys=True).encode()).hexdigest()
    Require(path.stem==identity and claim["request"]["snapshot"]==snapshot and
            claim["host_sha256"]==settings["host_sha256"],"owner claim scope changed")
    raw,_=ValidateRequest(claim["request"])
    Require(raw==claim["case"],"request differs from admission")
    folder=Path(claim["folder"])
    Require(folder.is_absolute() and folder.resolve(strict=True)==folder,"redirected capture")
    report_path=folder/"Report.json"
    admission_path=folder/"Admission.json"
    evidence=dict(report=str(report_path),sha256=Pin(report_path),admission_sha256=Pin(admission_path))
    admission=Read(admission_path,evidence["admission_sha256"])
    Require(dict(admission,folder=str(folder))==claim and
            Read(folder/"ProgressCaptureRequest.json")==claim["request"],"owner admission changed")
    report=Read(report_path,evidence["sha256"])
    measurements=report["measurements"]
    before=measurements["observations"]["healthy_control_before"]
    available={a["sha256"] for a in report["archives"]}
    if before.get("fillet_readings"):
        available.add(before["native_sha256"])
    if targets.isdisjoint(available):
        return None
    ValidReport(report,folder,case)
    native=folder/"Native"
    batch=report["native_batch"]
    Require(batch["case_count"]==1 and Path(batch["directory"])==native,"unexpected native batch")
    Read(native/"BatchManifest.json",batch["manifest_sha256"])
    cfg=report["configuration_sha256"]
    base=native/("Case"+cfg[:16])
    Require(Read(base/"ConfiguredCase.json",cfg)==case==measurements["configured_case"],"case binding changed")
    output=base/case["recipe"]
    receipt=Read(output/"receipt.json")
    Require(receipt==report["receipt"] and receipt["errors"]==0 and
            receipt["configuration_sha256"]==cfg==measurements["configuration_sha256"] and
            receipt["native_files"]==measurements["saves"] and
            Read(output/"measurements.json",receipt["measurement_receipt_sha256"])==measurements,
            "original native measurements disagree")
    Require(Read(path)==claim,"claim changed during comparison")
    cache=Path(profile["directory"])/"ComparisonPins"
    cache.mkdir(exist_ok=True)
    Require(cache.resolve(strict=True)==cache,"redirected comparison cache")
    seal=cache/path.name
    binding=dict(evidence=evidence,claim=Pin(path),snapshot=snapshot)
    if not seal.exists():
        Write(seal,binding)
    Require(Read(seal)==binding,"owner comparison evidence changed")
    return evidence


def SelectComparisons(profile,batch,entry):
    trial=entry["inference"]
    working=trial["working"]
    if not working:
        return
    config=Path(profile["config"])
    settings=Read(config,profile["sha256"])
    choices=trial["comparisons"]=[]
    reserved=[ControlTokens(item["selection"]["case"]) for item in entry["cases"]]
    hits={}
    for path in sorted((config.parent/"ProgressCapture").glob("*.json")):
        try:
            claim=Read(path)
            case=claim["normalized"]
            if case["recipe"]!="fillet-constant" or any(ControlTokens(case)&tokens for tokens in reserved):
                continue
            evidence=Resolve(path,claim,profile,batch["snapshot"],settings,set(working))
            if not evidence:
                continue
            probe=dict(entry,inference=dict(trial,working=deepcopy(working)))
            CompareWorking(probe,evidence)
            choices.append(dict(claim=path.name,revision=claim["revision"],**evidence))
            for pin,results in probe["inference"]["working"].items():
                if len(results)==1 and results[0]["status"] in ("native_field_match","native_field_conflict"):
                    hits.setdefault(pin,[]).append(results[0])
        except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError) as exc:
            choices.append(dict(claim=path.name,held=str(exc)[:240]))
    for pin,results in hits.items():
        statuses={r["status"] for r in results}
        if len(statuses)>1:
            working[pin][0].update(status="native_field_conflict",reason="native reports disagree")
        else:
            working[pin]=[results[0]]
        working[pin][0]["comparison_reports"]=[r["report"] for r in results]
