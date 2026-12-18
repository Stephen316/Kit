# SPDX-License-Identifier: MIT
"""Prepare blind-depth controls without granting native capture authority."""
import math
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaseEvidence import ControlTokens
from OperationFields import Require
from Records import digest


def Expectations(case):
    depth=case["options"]["hole_depth_mm"]
    states=[("baseline",case["parameters"]["diameter_mm"])]
    states += [(edit["parameter"],edit["parameters"]["diameter_mm"]) for edit in case["options"]["program"]["edits"]]
    result=[]
    for label,diameter in states:
        removed=math.pi*(diameter/2)**2*depth
        volume=8000-removed
        result.append(dict(state=label,depth_mm=depth,diameter_mm=diameter,body_count=1,volume_mm3=volume,
            center_of_mass_mm=[(160000-removed*10)/volume,10.0,(40000-removed*(10-depth/2))/volume]))
    return result


def Replay(plan,pin):
    Require(isinstance(plan,dict) and digest(plan)==pin and plan.get("schema")==1 and plan.get("mode")=="qualification"
            and plan.get("feature")=="family:holes:simple-hole" and plan.get("capture_authorized") is False,"plan changed")
    revision=plan.get("source_revision");Require(isinstance(revision,str) and len(revision)==40 and all(c in '0123456789abcdef' for c in revision),"invalid source revision")
    Require(all(isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value) for value in (plan.get("baseline"),plan.get("snapshot"))),"invalid evidence pin")
    Require(isinstance(plan.get("build"),str) and plan["build"] and len(plan["build"])<=128,"invalid native build")
    cases=plan["cases"]
    Require([row["role"] for row in cases]==["training_a","training_b","validation_a","validation_b"],"roles changed")
    seen=set();depths=set()
    for row,expected_depth in zip(cases,(2.5,4.0,6.0,7.5),strict=True):
        case=row["case"];Require(case.get("recipe")=="hole-depth-qualification" and ValidateSolid(case)==case
            and row["case_sha256"]==digest(case) and row["tokens"]==sorted(ControlTokens(case)),"case changed")
        Require(seen.isdisjoint(row["tokens"]),"control roles overlap");seen.update(row["tokens"])
        depth=case["options"]["hole_depth_mm"];Require(depth==expected_depth and depth not in depths,"depths overlap or changed");depths.add(depth)
        expected=Expectations(case)
        Require(row["expectation"]==expected and row["expectation_sha256"]==digest(expected),"expectation changed")
    return dict(status="prepared",plan_sha256=pin,capture_authorized=False,cases=cases)


def Prepare(exposed, claimed, source_revision, baseline, snapshot, build):
    Require(isinstance(source_revision,str) and len(source_revision)==40 and all(c in '0123456789abcdef' for c in source_revision),"invalid source revision")
    Require(all(isinstance(pin,str) and len(pin)==64 and all(c in '0123456789abcdef' for c in pin) for pin in (baseline,snapshot)),"invalid evidence pin")
    Require(isinstance(build,str) and build and len(build)<=128,"invalid native build")
    Require(all(isinstance(token,str) for token in exposed) and all(isinstance(token,str) for token in claimed),"invalid exposure or claim")
    forbidden=set(exposed)|set(claimed); cases=[]
    for role,depth in zip(("training_a","training_b","validation_a","validation_b"),(2.5,4.0,6.0,7.5),strict=True):
        selected=None
        for diameter in (6.37,6.51,6.73,7.19):
            case=ValidateSolid(dict(recipe="hole-depth-qualification",parameters=dict(diameter_mm=diameter),options=dict(hole_depth_mm=depth)))
            program=case["options"]["program"]
            Require(ValidateSolid(case)==case and program["operation"]["end"]["kind"]=="blind"
                    and program["operation"]["end"]["depth1_mm"]==depth,"blind depth did not roundtrip")
            tokens=set(ControlTokens(case))
            if forbidden.isdisjoint(tokens):
                expected=Expectations(case)
                selected=dict(role=role,case=case,case_sha256=digest(case),tokens=sorted(tokens),expectation=expected,expectation_sha256=digest(expected));break
        Require(selected is not None,"qualification controls overlap exposure or claims")
        forbidden.update(selected["tokens"]);cases.append(selected)
    plan=dict(schema=1,mode="qualification",feature="family:holes:simple-hole",source_revision=source_revision,
              baseline=baseline,snapshot=snapshot,build=build,cases=cases,capture_authorized=False)
    pin=digest(plan);Replay(plan,pin)
    return dict(plan=plan,sha256=pin)
