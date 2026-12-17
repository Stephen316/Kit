# SPDX-License-Identifier: MIT
"""Learn the angle binding from independent profile and sweep edits."""
from hashlib import sha256
from pathlib import Path
from CaseEvidence import CaseEvidence, CompareNative
from OperationFields import Inputs, OwnerInputs, Require, Fit, Verify
from Records import digest


def MidplaneTrial(groups,findings,build,published):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    targets={}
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
        stream=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
        exposure.update(["archive:"+f["source"],"resolved:"+sha256(stream).hexdigest()])
    Require(targets,"no unique single-angle revolve owner")
    examples,controls,reserved,signatures=[],[],[],[]
    for group in groups.values():
        for item in group:
            if item[2]["case"]["recipe"]!="revolve-midplane":
                continue
            case=CaseEvidence(item)
            if any(s["source"] in targets for s in case["samples"]):
                reserved.extend(case["samples"])
                exposure.update(case["tokens"])
                continue
            if not exposure.isdisjoint(case["tokens"]):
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
    return dict(candidate=candidate,rule=digest(candidate),controls=controls,training_saves=len(examples),
                sources=[s[8:] for s in exposure if s.startswith("archive:") and s[8:] not in targets],
                exposure=sorted(exposure),retries=retries,reloaded=bool(published),status="needs_independent_validation",
                portable_complete=False,native_acceptance="not_established")
