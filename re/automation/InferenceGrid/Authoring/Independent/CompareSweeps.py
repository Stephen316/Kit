# SPDX-License-Identifier: MIT
"""Check working projections against source-bound captures outside qualification."""
from pathlib import Path
from CaseEvidence import ControlTokens, Observe
from OperationFields import Examples, Require, Verify
from ProgressCapture import Read
from Records import digest
from SelectComparisons import Resolve


def CompareSweeps(profile,batch,entry):
    trial=entry["inference"]
    plan=trial["candidate"]["plan"]
    pending=trial["working"]
    wanted=set(pending)-trial["retries"].keys()
    if not wanted:
        return
    config=Path(profile["config"])
    settings=Read(config,profile["sha256"])
    reserved=set(trial["exposure"])
    for item in entry["cases"]:
        reserved.update(ControlTokens(item["selection"]["case"]))
    hits={}
    choices=trial["comparisons"]=[]
    for path in sorted((config.parent/"ProgressCapture").glob("*.json")):
        try:
            claim=Read(path)
            case=claim["normalized"]
            if case["recipe"]!=plan["recipe"]:
                continue
            evidence=Resolve(path,claim,profile,batch["snapshot"],settings,wanted)
            if not evidence:
                continue
            Require(reserved.isdisjoint(ControlTokens(case)),"sweep control overlaps previous evidence")
            report=Read(Path(evidence["report"]),evidence["sha256"])
            sources={a["file"]:Path(a["path"]).read_bytes() for a in report["archives"]}
            samples=Examples(report["measurements"],sources,digest(report),observer=Observe)
            choices.append(dict(claim=path.name,**evidence))
            for sample in samples:
                pin=sample["source"]
                if pin in wanted:
                    hits.setdefault(pin,[]).append((sample,evidence["sha256"],claim["revision"]))
        except (ValueError,KeyError,OSError,TypeError,AttributeError) as error:
            choices.append(dict(claim=path.name,held=str(error)[:240]))
    for pin,records in hits.items():
        try:
            Require(len(records)==1,"ambiguous native sweep evidence")
            sample,report,revision=records[0]
            feature,=[f for f in sample["native"]["feature_tree"] if not f["suppressed"]
                      and (f.get("operation") or {}).get("kind")=="revolve"]
            op=feature["operation"]
            Require(op["type"]==1 and op["angle2_rad"]==0 and feature["name"]==pending[pin]["name"],
                    "native sweep owner mismatch")
            row=dict(pending[pin]["row"],source=pin,build=sample["build"],checkpoint=sample["checkpoint"],
                     observed={"angle1_rad":op["angle1_rad"]})
            match,=Verify(plan,[row])
            trial["retries"][pin]=dict(fields=match["fields"],owner=match["owner"],checkpoint=sample["checkpoint"],
                native=digest(sample["native"]),report=report,build=sample["build"],revision=revision,
                exposure="native_comparison")
        except (ValueError,KeyError,TypeError) as error:
            pending[pin]["reason"]=str(error)[:240]
