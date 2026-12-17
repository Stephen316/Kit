# SPDX-License-Identifier: MIT
"""Learn the angle binding from independent profile and sweep edits."""
import json
from hashlib import sha256
from ReplayRetained import ReadBytes
from pathlib import Path
from CaseEvidence import CaseEvidence, CompareNative
from OperationFields import Inputs, OwnerInputs, Require, Fit, Verify
from Records import digest


def MidplaneTrial(groups,findings,build,published):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    targets={}
    names={}
    validation={v["source"] for receipt in published["receipts"] for v in receipt["matches"]} if published else set()
    excluded=set()
    exposure=set()
    for f in findings:
        if "path" not in f or f["source"] in targets:
            continue
        raw=Path(f["path"]).read_bytes()
        Require(sha256(raw).hexdigest()==f["source"],"changed revolve source")
        document=open_document(raw,source_format="solidworks.sldprt",strict=True,
                               include_brep=False,include_tessellation=False)
        owners=[s for s in document.feature_timeline if s.attributes.get("native_type")=="Revolve"]
        if len(owners)!=1:
            continue
        row=OwnerInputs(raw,document,owners[0],False)
        if list(row["signature"]["parameters"].values())!=["rad"]:
            continue
        targets[f["source"]]=row
        names[f["source"]]=owners[0].name
        stream=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
        tokens={"archive:"+f["source"],"resolved:"+sha256(stream).hexdigest()}
        excluded.update(tokens)
        if f["source"] not in validation:
            exposure.update(tokens)
    Require(targets,"no unique single-angle revolve owner")
    roster={}
    for group in groups.values():
        for item in group:
            if item[2]["case"]["recipe"]=="revolve-midplane":
                roster.setdefault(item[0],{})[item[1]]=item
    reserved=[]
    assigned=set()
    for run,items in roster.items():
        for path in run.glob("NativeCheckpoints/*/*.json"):
            checkpoint=json.loads(ReadBytes(path))
            pins=targets.keys() & set(checkpoint["files"].values())
            if not pins:
                continue
            Require(path.stem==digest(checkpoint) and checkpoint["exhausted"] is None
                    and len(checkpoint["outcomes"])==1,"invalid sweep checkpoint")
            key,outcome=next(iter(checkpoint["outcomes"].items()))
            item=items.get("solidworks:"+key[:16])
            if item is None:
                continue
            Require(outcome is None and assigned.isdisjoint(pins),"ambiguous sweep evidence")
            case=CaseEvidence(item)
            matches=[t for t in case["samples"] if t["source"] in pins and t["checkpoint"]==path.stem]
            Require(len(matches)==len(pins),"unbound sweep archive")
            assigned.update(pins)
            reserved.extend(matches)
            exposure.update(case["tokens"])
    examples,controls,signatures=[],[],[]
    for group in groups.values():
        for item in group:
            if item[2]["case"]["recipe"]!="revolve-midplane":
                continue
            case=CaseEvidence(item)
            if not exposure.isdisjoint(case["tokens"]) or not excluded.isdisjoint(case["tokens"]):
                continue
            angles=set()
            for sample in case["samples"]:
                Require(sample["build"]==build,"different revolve control build")
                row=Inputs(sample["raw"])
                feature,=[f for f in sample["native"]["feature_tree"] if f["name"]=="RecipeFeature"]
                op=feature["operation"]
                Require(op["kind"]=="revolve" and op["type"]==1 and op["angle2_rad"]==0,"wrong revolve control")
                angles.add(op["angle1_rad"])
                if row["signature"] not in signatures:
                    signatures.append(row["signature"])
                examples.append(dict(row,build=build,source=sample["source"],checkpoint=sample["checkpoint"],
                                     observed={"angle1_rad":op["angle1_rad"]}))
            Require(len(angles)>1,"missing sweep edit")
            controls.append(case["source"])
            exposure.update(case["tokens"])
            if len(controls)==4:
                break
        if len(controls)==4:
            break
    Require(len(controls)==4,"insufficient independent revolve controls")
    candidate=published["candidate"] if published else dict(plan=dict(recipe="revolve-midplane",
        build=build,signatures=signatures,bindings=Fit(examples)))
    plan=candidate["plan"]
    Require(plan["build"]==build and set(plan["bindings"])=={"angle1_rad"},"unresolved sweep")
    Verify(plan,examples)
    Require(any(r["signature"] in plan["signatures"] for r in targets.values()),"unknown sweep signature")
    retries={}
    for sample in reserved:
        pin=sample["source"]
        if pin in targets:
            from OperationFields import Decode
            fields=Decode(plan,dict(targets[pin],build=sample["build"]))
            CompareNative("learning",fields,sample["native"])
            retries[pin]=dict(fields=fields,checkpoint=sample["checkpoint"],native=digest(sample["native"]),
                              exposure="retained_replay")
    working={pin:dict(row=row,name=names[pin],reason="source-bound native evidence required",
                      fields={k:row["values"][v] for k,v in plan["bindings"].items()})
             for pin,row in targets.items() if row["signature"] in plan["signatures"]}
    return dict(working=working,candidate=candidate,rule=digest(candidate),controls=controls,training_saves=len(examples),
                sources=sorted(s[8:] for s in exposure if s.startswith("archive:") and s[8:] not in targets),
                exposure=sorted(exposure),retries=retries,reloaded=bool(published),status="needs_independent_validation",
                portable_complete=False,native_acceptance="not_established")
