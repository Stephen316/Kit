# SPDX-License-Identifier: MIT
"""Prepare disjoint qualification-only hole support depth controls."""
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaseEvidence import ControlTokens
from OperationFields import Require
from Records import digest


def Prepare(exposed,claimed,source_revision,baseline,snapshot,build):
    Require(isinstance(source_revision,str) and len(source_revision)==40 and all(c in '0123456789abcdef' for c in source_revision),"invalid source revision")
    Require(all(isinstance(pin,str) and len(pin)==64 and all(c in '0123456789abcdef' for c in pin) for pin in (baseline,snapshot)),"invalid baseline or snapshot pin")
    Require(isinstance(build,str) and build and len(build)<=128,"invalid native build")
    Require(all(isinstance(token,str) for token in exposed) and all(isinstance(token,str) for token in claimed),"invalid exposure or claim tokens")
    forbidden=set(exposed)|set(claimed);roles=("training_a","training_b","validation_a","validation_b");cases=[]
    for role,height in zip(roles,(8.0,12.0,16.0,20.0),strict=True):
        selected=None
        for diameter in (6.37,6.51,6.73,7.19):
            raw=dict(recipe="hole-support-qualification",parameters=dict(diameter_mm=diameter),options=dict(seed_height_mm=height))
            normalized=ValidateSolid(raw);program=normalized["options"]["program"]
            Require(normalized["options"]["seed_height_mm"]==height and program["seed"]["height_mm"]==height
                    and program["profile"]["origin_mm"]==[10.0,10.0,height]
                    and program["operation"]["center_mm"]==[10.0,10.0,height],"challenge seed does not roundtrip")
            Require(ValidateSolid(normalized)==normalized,"challenge recipe roundtrip differs")
            tokens=set(ControlTokens(normalized))
            if forbidden.isdisjoint(tokens):
                selected=dict(role=role,case=normalized,tokens=sorted(tokens),case_sha256=digest(normalized));break
        Require(selected is not None,"qualification controls overlap exposure or claims")
        forbidden.update(selected["tokens"]);cases.append(selected)
    plan=dict(schema=1,mode="qualification",feature="family:holes:simple-hole",source_revision=source_revision,
              baseline=baseline,snapshot=snapshot,build=build,cases=cases,capture_authorized=False)
    return dict(plan=plan,sha256=digest(plan))
