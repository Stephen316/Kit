# SPDX-License-Identifier: MIT
"""Prepare and analyse a bounded explicit P04 face-identity calibration."""
import math
import sys
from pathlib import Path
from hashlib import sha256

from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CutControlAliases import Tokens
from OperationFields import Require,ReadBytes
from ProgressCapture import Worktree
from P04CaptureRequest import ValidateP04Request
from Records import digest

ROLES=("training_a","training_b","validation_a","validation_b")
FEATURE="family:extrude:cut-extrude"


def Pin(value,length):
    return isinstance(value,str) and len(value)==length and all(c in '0123456789abcdef' for c in value)


def ExposurePin(exposed):
    result=sha256()
    for token in sorted(set(exposed)):
        encoded=token.encode("utf-8")
        result.update(len(encoded).to_bytes(8,"big"))
        result.update(encoded)
    return result.hexdigest()


def CheckExposure(plan,exposed):
    if plan.get("schema")==2:
        Require(plan["exposure_sha256"]==ExposurePin(exposed),"face calibration exposure changed")


def Prepare(exposed,claimed,revision,baseline,snapshot,build,reader):
    Require(Pin(revision,40) and Pin(baseline,64) and Pin(snapshot,64) and isinstance(build,str) and build,"invalid calibration scope")
    Require(isinstance(reader,dict) and set(reader)=={"root","revision","manifest_sha256"} and isinstance(reader["root"],str)
            and Pin(reader["revision"],40) and Pin(reader["manifest_sha256"],64),"invalid typed reader pin")
    Require(isinstance(exposed,(list,tuple,set,frozenset)) and isinstance(claimed,(list,tuple,set,frozenset))
            and all(isinstance(t,str) for t in exposed) and all(isinstance(t,str) for t in claimed),"invalid exposure or claim tokens")
    forbidden=set(exposed)|set(claimed);initial=sorted(set(claimed));rows=[]
    for i,role in enumerate(ROLES):
        selected=None
        for j in range(8):
            width=42.3+3*i+j*.17;height=23.1+2*i+j*.11;depth=11.2+i+j*.13
            case=ValidateSolid(dict(recipe="P04",parameters=dict(width_mm=width,height_mm=height,depth_mm=depth,
                cut_width_mm=8.1+i*.7,cut_height_mm=6.2+i*.5,cut_depth_mm=3.1+i*.4),
                options=dict(basis="XY",direction=1,termination="blind")))
            request=dict(case=case,feature=FEATURE,snapshot=snapshot,discriminator="p04-face-occurrence:"+role)
            ValidateP04Request(request);Require(ValidateSolid(case)==case,"P04 control failed roundtrip")
            tokens=set(Tokens(case))
            if forbidden.isdisjoint(tokens):
                selected=dict(role=role,case=case,case_sha256=digest(case),tokens=sorted(tokens));break
        Require(selected is not None,"P04 face controls overlap exposure or claims")
        forbidden.update(selected["tokens"]);rows.append(selected)
    plan=dict(schema=2,exposure_sha256=ExposurePin(exposed),scope="p04-explicit-face-only",source_revision=revision,baseline=baseline,snapshot=snapshot,
              build=build,reader=reader,excluded_tokens=initial,cases=rows,capture_authorized=False)
    pin=digest(plan);Replay(plan,pin)
    return dict(plan=plan,sha256=pin)


def Replay(plan,pin):
    Require(isinstance(plan,dict) and digest(plan)==pin and plan.get("schema") in (1,2) and plan.get("scope")=="p04-explicit-face-only"
            and plan.get("capture_authorized") is False,"face calibration plan changed")
    Require(Pin(plan.get("source_revision"),40) and Pin(plan.get("baseline"),64) and Pin(plan.get("snapshot"),64)
            and isinstance(plan.get("build"),str) and plan["build"],"face calibration pins invalid")
    reader=plan.get("reader");Require(isinstance(reader,dict) and set(reader)=={"root","revision","manifest_sha256"}
            and isinstance(reader["root"],str) and Pin(reader["revision"],40) and Pin(reader["manifest_sha256"],64),"face reader changed")
    if plan["schema"]==2:
        Require(Pin(plan.get("exposure_sha256"),64),"invalid face exposure digest")
    excluded=plan.get("excluded_tokens");Require(isinstance(excluded,list) and excluded==sorted(set(excluded)) and all(isinstance(t,str) for t in excluded),"face excluded tokens differ")
    rows=plan["cases"];Require([r["role"] for r in rows]==list(ROLES),"face calibration roles changed")
    seen=set(excluded)
    for row in rows:
        case=row["case"];Require(case.get("recipe")=="P04" and ValidateSolid(case)==case and row["case_sha256"]==digest(case)
                and row["tokens"]==sorted(Tokens(case)),"face calibration case changed")
        ValidateP04Request(dict(case=case,feature=FEATURE,snapshot=plan["snapshot"],discriminator="p04-face-occurrence:"+row["role"]))
        Require(seen.isdisjoint(row["tokens"]),"face calibration roles overlap");seen.update(row["tokens"])
    return dict(status="prepared",plan_sha256=pin,cases=rows,capture_authorized=False)


def Requests(plan,pin):
    rows=Replay(plan,pin)["cases"];requests={}
    for row in rows:
        request=dict(case=row["case"],feature=FEATURE,snapshot=plan["snapshot"],discriminator="p04-face-occurrence:"+pin+":"+row["role"])
        ValidateP04Request(request);requests[row["role"]]=request
    return dict(plan_sha256=pin,requests=requests,capture_authorized=False)


def Observe(sample,build):
    from convert import open_document
    raw=sample["raw"];Require(sha256(raw).hexdigest()==sample["source"] and sample["build"]==build,"face sample source or build differs")
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    sketches=[s for s in doc.sketches if s.attributes.get("support_plane_source")=="typed-archive-face"]
    Require(len(sketches)==1,"typed face-supported profile ambiguous");sketch=sketches[0]
    planes=[p for p in doc.support_planes if p.id==sketch.support_plane_id];Require(len(planes)==1 and planes[0].support_selection_id,"typed face selection missing")
    selections=[s for s in doc.selections if s.id==planes[0].support_selection_id]
    Require(len(selections)==1 and selections[0].query.get("kind")=="historical_face_occurrence" and selections[0].query.get("role")=="sketch_support","typed historical face missing")
    selection=selections[0];query=selection.query;occ=query.get("native_occurrence");producer=query.get("native_source_id")
    Require(type(occ) is int and occ>0 and type(producer) is int and producer>0 and selection.provenance is not None
            and any(s.record_kind=="cut-face-cap" and s.stream=="Contents/Config-0-ResolvedFeatures" and s.length>0 for s in selection.provenance.spans),"typed cap identity unproven")
    bosses=[f for f in doc.feature_timeline if f.attributes.get("native_object_id")==producer and f.attributes.get("native_type")=="Extrusion" and not f.suppressed]
    Require(len(bosses)==1,"typed cap producer ambiguous");boss=bosses[0];attrs=boss.attributes
    Require(sample["native"].get("open_status")=={"errors":0,"warnings":0},"native reopen unhealthy")
    native=[s for s in sample["native"]["sketches"] if s["name"]==sketch.name];Require(len(native)==1,"native profile ambiguous")
    face=native[0].get("support_face_identity");Require(isinstance(face,dict) and face.get("status")=="measured"
        and face.get("support_type")==2 and face.get("feature_name")==boss.name and face.get("feature_type")=="Extrusion"
        and face.get("identity_scope")=="same_document_same_capture" and face.get("archive_occurrence") is None
        and face.get("native_to_archive_correspondence")=="not_established","native support identity unavailable")
    faces=face.get("faces");selected=face.get("selected_face_index")
    Require(isinstance(faces,list) and type(selected) is int and 0<=selected<len(faces)
        and all(isinstance(f,dict) and f.get("index")==i and type(f.get("is_selected")) is bool for i,f in enumerate(faces))
        and [i for i,f in enumerate(faces) if f["is_selected"]]==[selected],"native selected face is ambiguous")
    identity=face.get("selected_numeric_identity");candidate=faces[selected].get("numeric_identity")
    Require(isinstance(identity,dict) and identity.get("status")=="observed" and identity==candidate
        and type(identity.get("face_id")) is int and type(identity.get("feature_id")) is int,"numeric native identity unavailable")
    normal=faces[selected].get("normal");Require(isinstance(normal,list) and len(normal)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in normal)
        and math.isclose(sum(v*v for v in normal),1,abs_tol=1e-8),"selected cap normal unavailable")
    opposite=[]
    for item in faces:
        n=item.get("normal");ids=item.get("numeric_identity")
        if isinstance(n,list) and len(n)==3 and all(type(v) in (int,float) and math.isfinite(v) for v in n) and math.isclose(sum(a*b for a,b in zip(n,normal,strict=True)),-1,abs_tol=1e-8):
            Require(isinstance(ids,dict) and ids.get("status")=="observed" and type(ids.get("face_id")) is int,"opposite cap identity unavailable")
            opposite.append(ids["face_id"])
    Require(len(opposite)==1 and opposite[0]!=identity["face_id"],"opposite cap is absent or not distinguishable")
    Require(identity["face_id"]==occ,"numeric native face id does not match typed cap occurrence")
    return dict(source=sample["source"],checkpoint=sample["checkpoint"],owner=sketch.id,producer=boss.id,occurrence=occ,
                native_face_id=identity["face_id"],native_feature_id=identity["feature_id"],opposite_native_face_id=opposite[0],
                signature=dict(producer_family=attrs.get("family_code"),producer_schema=attrs.get("schema_code"),
                               producer_operation=attrs.get("operation_code"),producer_termination=attrs.get("termination_code")),
                typed_provenance=[dict(stream=s.stream,offset=s.offset,length=s.length,record_kind=s.record_kind) for s in selection.provenance.spans])


def _Evaluate(plan,pin,cases,exposed,claimed,roles,frozen=None,frozen_pin=None):
    capture=Path(__file__).resolve().parents[5];Worktree(capture,plan["source_revision"])
    root=Path(plan["reader"]["root"]).resolve(strict=True);Worktree(root,plan["reader"]["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==plan["reader"]["manifest_sha256"],"face reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong face reader")
    from convert.adapters.solidworks import SldprtArchive
    rows=Replay(plan,pin)["cases"];Require(isinstance(cases,dict) and set(cases)==set(roles),"calibration case roster differs")
    Require(isinstance(exposed,(list,tuple,set,frozenset)) and isinstance(claimed,(list,tuple,set,frozenset))
            and all(isinstance(t,str) for t in exposed) and all(isinstance(t,str) for t in claimed),"invalid current exposures")
    CheckExposure(plan,exposed)
    seen=set(plan["excluded_tokens"])|set(exposed)|set(claimed);actual=set();observations={};model=None;model_pin=None;training=None
    for row in rows:
        role=row["role"]
        if role not in roles:continue
        case=cases[role];Require(ValidateSolid({k:v for k,v in case["case"].items() if k!="id"})==row["case"]
                and set(row["tokens"])<=set(case["tokens"]) and seen.isdisjoint(case["tokens"]),"calibration actual evidence overlaps")
        seen.update(case["tokens"]);actual.update(case["tokens"]);samples=case["samples"]
        Require(isinstance(samples,list) and len(samples)>=2 and all("archive:"+s["source"] in case["tokens"]
                and "checkpoint:"+s["checkpoint"] in case["tokens"] for s in samples),"calibration source pins missing")
        for sample in samples:
            data=SldprtArchive.from_bytes(sample["raw"]).require("Contents/Config-0-ResolvedFeatures")
            Require("resolved:"+sha256(data).hexdigest() in case["tokens"],"resolved source token missing")
        values=[Observe(sample,plan["build"]) for sample in samples]
        Require(len({v["source"] for v in values})==len(values),"duplicate face archives")
        observations[role]=values
        if role=="training_b":
            rows_training=[v for r in ROLES[:2] for v in observations[r]];signature=rows_training[0]["signature"]
            Require(all(v["signature"]==signature for v in rows_training),"training face producer shape differs")
            model=dict(scope="p04-explicit-face-only",signature=signature,relation="native_face_id_equals_typed_cap_occurrence")
            model_pin=digest(model)
            training=dict(status="training_candidate",plan_sha256=pin,model=model,model_sha256=model_pin,
                          observations=dict(observations),training_tokens=sorted(actual),publication=False,hole_occurrence="not_established")
            if frozen is not None:
                Require(digest(frozen)==frozen_pin and frozen==training,"frozen face training changed")
        elif role in ROLES[2:]:
            Require(frozen is not None and model is not None and digest(model)==model_pin and all(v["signature"]==model["signature"] for v in values),
                    "held-out face producer shape differs")
    Require(ReadBytes(root/"re/automation/Corpus.json")==manifest,"face reader manifest changed");Worktree(root,plan["reader"]["revision"]);Worktree(capture,plan["source_revision"])
    if tuple(roles)==ROLES[:2]:return training
    return dict(status="p04_calibration_only",plan_sha256=pin,model=model,model_sha256=model_pin,observations=observations,
                excluded_tokens=sorted(actual),training_sha256=frozen_pin,hole_occurrence="not_established",publication=False,native_acceptance="not_established")


def VerifyTraining(plan,pin,cases,exposed,claimed):
    return _Evaluate(plan,pin,cases,exposed,claimed,ROLES[:2])


def Verify(plan,pin,cases,exposed,claimed,frozen,frozen_pin):
    Require(isinstance(frozen,dict) and Pin(frozen_pin,64),"frozen face training unavailable")
    return _Evaluate(plan,pin,cases,exposed,claimed,ROLES,frozen,frozen_pin)
