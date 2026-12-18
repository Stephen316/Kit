# SPDX-License-Identifier: MIT
"""Compare already projected working fields with separate fresh-process evidence."""
from pathlib import Path
from CaseEvidence import ControlTokens, Observe
from OperationFields import Examples, Require
from ProgressCapture import Read, ValidReport
from Records import digest


def CompareWorking(entry, evidence):
    trial=entry["inference"]
    path=Path(evidence["report"])
    report=Read(path,evidence["sha256"])
    admission=Read(path.parent/"Admission.json",evidence["admission_sha256"])
    ValidReport(report,path.parent,admission["normalized"])
    Require(report["case"]["recipe"]=="fillet-constant" and
            ControlTokens(report["case"]).isdisjoint(trial["exposure"]), "working comparison overlaps training")
    Require(all(ControlTokens(report["case"]).isdisjoint(ControlTokens(item["selection"]["case"]))
                for item in entry["cases"]), "working comparison overlaps qualification")
    measurements=report["measurements"]
    sources={a["file"]:Path(a["path"]).read_bytes() for a in report["archives"]}
    samples=Examples(measurements,sources,digest(report),observer=Observe)
    obs=measurements["observations"]
    before,after=(obs["healthy_control_"+phase] for phase in ("before","after"))
    Require(before.get("fillet_readings",[])==after.get("fillet_readings",[]),"control fillet changed on reopen")
    stock=before["native_sha256"]
    native={stock:before.get("fillet_readings",[])}
    prior=set(trial["sources"])|{v["source"] for receipt in trial["validation"] for v in receipt["matches"]}
    for sample in samples:
        pin=sample["source"]
        Require(pin not in native and pin not in prior,"repeated comparison source")
        native[pin]=[dict(name=f["name"],error=f["error_code"],warning=f["warning"],
                          radius_m=f["operation"]["radius_m"],multiple=f["operation"]["multiple_radius"],
                          asymmetric=f["operation"]["asymmetric"],dimensions=f["dimensions"])
                     for f in sample["native"]["feature_tree"]
                     if not f["suppressed"] and (f.get("operation") or {}).get("kind")=="fillet"]
    for pin,results in trial["working"].items():
        if pin not in native or len(results)!=1 or len(native[pin])!=1:
            continue
        result,=results
        if result["status"]!="candidate":
            continue
        reading,=native[pin]
        dimensions=[d for d in reading["dimensions"] if d["name"]==trial["candidate"]["plan"]["bindings"]["radius_m"]]
        if (reading["error"] or reading["warning"] or reading["multiple"] or reading["asymmetric"]
                or reading["name"]!=result["name"] or len(dimensions)!=1):
            continue
        match=result["radius"]["value"]==reading["radius_m"]==dimensions[0]["system_value"]
        result.update(status="native_field_match" if match else "native_field_conflict",
                      reason="source-specific comparison", report=evidence["sha256"],native=reading,comparison_path=str(path),
                      reader_build=measurements["exact_application_build"],capture_revision=admission["revision"])
        if pin!=stock:
            result["build"]=measurements["exact_application_build"]
