# SPDX-License-Identifier: MIT
"""Learn local hole-profile circles without assuming their unresolved support frame."""
import json
import math
import sqlite3
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from OperationFields import ReadBytes, Require
from ReplayRetained import Candidates, SourceKey
from Records import digest
from SketchCircleGeometry import Close
from SketchLengthTransfer import Preflight
from VerifyRules import CheckFrozen


def Typed(raw):
    from convert import open_document
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    Require(len(doc.sketches)==2,"unsupported sketch roster")
    from interchange.history import HoleFeature
    holes=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Cut"
           and (getattr(f.definition,"object_data",{}).get("native_class")=="moSketchHole" or isinstance(f.definition,HoleFeature)) and not f.suppressed]
    Require(len(holes)==1 and holes[0].sketch_id,"ambiguous typed hole feature")
    sketches=[s for s in doc.sketches if s.id==holes[0].sketch_id]
    Require(len(sketches)==1,"ambiguous hole profile")
    sketch=sketches[0]
    steps=[f for f in doc.feature_timeline if f.sketch_id==sketch.id and f.attributes.get("native_type")=="Sketch"]
    Require(len(steps)==1 and not steps[0].suppressed and steps[0].attributes.get("native_object_id")==sketch.attributes.get("native_object_id"),"ambiguous typed hole sketch")
    circles=[e for e in sketch.entities if e.kind.value=="circle"]
    profiles=[e for e in circles if e.construction is not True]
    Require(circles and len(profiles)<=1,"ambiguous hole profile circle")
    circle=(profiles or circles)[0];center=[circle.geometry.center.x,circle.geometry.center.y];radius=circle.geometry.radius
    Require(all(Close([e.geometry.center.x,e.geometry.center.y],center) and Close([e.geometry.radius],[radius]) for e in circles),
            "ambiguous hole profile circle")
    Require(all(type(v) in (int,float) and math.isfinite(v) for v in center) and type(radius) in (int,float)
            and math.isfinite(radius) and radius>0,"invalid typed circle")
    points=[e for e in sketch.entities if e.kind.value=="point" and Close([e.geometry.point.x,e.geometry.point.y],center)]
    Require(len(points)==1 or (not points and circle.construction is False and sketch.attributes.get("native_profile_count")==1),
            "ambiguous typed center point")
    spans=[dict(stream=s.stream,offset=s.offset,length=s.length,record_kind=s.record_kind) for s in (circle.provenance.spans if circle.provenance else ())]
    Require(spans and all(s["stream"]=="Contents/Config-0-ResolvedFeatures" and s["length"]>0 for s in spans),"missing typed circle provenance")
    return dict(shape=["moSketchHole","circle"],owner=sketch.id,owner_name=sketch.name,feature=holes[0].id,
                feature_name=holes[0].name,circle=circle.id,center_local_mm=center,radius_mm=radius,diameter_mm=radius*2,provenance=spans,
                reader_construction=circle.construction,construction_status="unverified",support_status="unverified",world_position_status="unverified")


def Observe(case,build):
    observations=[]
    for sample in case["samples"]:
        Require(sample["build"]==build,"different native build");typed=Typed(sample["raw"])
        sketches=[s for s in sample["native"]["sketches"] if s["name"]==typed["owner_name"]]
        Require(len(sketches)==1 and sketches[0]["support_type"]==2,"native face sketch differs");native=sketches[0]
        features=[f for f in sample["native"]["feature_tree"] if f["type"]=="ProfileFeature" and f["name"]==native["name"]]
        holes=[f for f in sample["native"]["feature_tree"] if f["type"]=="SketchHole" and f["name"]==typed["feature_name"]]
        Require(len(features)==len(holes)==1 and not any(f[k] for f in features+holes for k in ("suppressed","error_code","warning")),"native hole owner differs")
        operation=holes[0].get("operation")
        Require(isinstance(operation,dict) and operation.get("kind")=="simple_hole" and type(operation.get("diameter_m")) in (int,float)
                and math.isclose(operation["diameter_m"]*1000,typed["diameter_mm"],rel_tol=1e-10,abs_tol=1e-9),"native hole diameter differs")
        entities=[e for e in native["entities"] if e["type"]==1 and e["construction"] is not True]
        Require(len(entities)==1 and entities[0]["construction"] is False,"native hole circle ambiguous")
        circle=entities[0];t=native["model_to_sketch_transform"]
        Require(len(t)==16 and all(type(v) in (int,float) and math.isfinite(v) for v in t)
                and math.isclose(t[12],1,abs_tol=1e-10) and all(math.isclose(v,0,abs_tol=1e-12) for v in t[13:]),"unsupported native sketch transform")
        axes=[[t[i],t[3+i],t[6+i]] for i in range(3)]
        world=circle["center_world_mm"];local=[sum(world[j]*axes[i][j] for j in range(3))+t[9+i]*1000 for i in range(3)]
        Require(Close(typed["center_local_mm"],local[:2]) and math.isclose(local[2],0,abs_tol=1e-8)
                and math.isclose(typed["radius_mm"],circle["radius_mm"],rel_tol=1e-10,abs_tol=1e-9)
                and math.isclose(native["section_area_mm2"],math.pi*typed["radius_mm"]**2,rel_tol=1e-10,abs_tol=1e-8),"native local circle differs")
        observations.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],**typed))
    return dict(source=case["source"],tokens=case["tokens"],observations=observations)


def Learn(store_path,baseline,build):
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();frozen=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(frozen is not None,"unknown frozen registry");record=json.loads(frozen[0]);Require(digest(record)==baseline,"changed frozen registry");CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(reader));import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader),"wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None)
        rows=sorted((r for g in groups.values() for r in g if r[2]["case"]["recipe"]=="hole-simple"),key=lambda r:tuple(SourceKey(r)))
        allowed=frozenset(r[0] for r in db.execute("select token from exposure group by token having min(owner)='training' and max(owner)='training'"))
        seen=set();attempted=set();cache={};held=[]
        def select():
            selected=[]
            for row in rows:
                key=tuple(SourceKey(row))
                if key in attempted:continue
                attempted.add(key)
                try:
                    case=Preflight(db,row,checkpoint_index=cache,training=allowed)
                    if not seen.isdisjoint(case["tokens"]):continue
                    seen.update(case["tokens"])
                    try:selected.append(Observe(case,build))
                    except (ValueError,TypeError,KeyError,OSError) as exc:
                        if 'native' in str(exc).lower():raise RuntimeError('native control counterexample: '+str(exc)[:160]) from exc
                        held.append(dict(source=case["source"],tokens=case["tokens"],reason=str(exc)[:180]));continue
                    if len(selected)==2:return selected
                except (ValueError,TypeError,KeyError,OSError):continue
            raise ValueError("insufficient disjoint hole training controls")
        training=select();obs=[o for c in training for o in c["observations"]]
        Require(len({o["radius_mm"] for o in obs})>=2,"hole training lacks radius variation")
        centers=[]
        for o in obs:
            if o["center_local_mm"] not in centers:centers.append(o["center_local_mm"])
        candidate=dict(shape=["moSketchHole","circle"],centers=centers,center_scope="observed_values_only",status="training_candidate")
        pin=digest(candidate);challenge=select();Require(digest(candidate)==pin,"hole candidate changed before challenge")
        mismatches=[o for c in challenge for o in c["observations"] if o["shape"]!=candidate["shape"] or not any(Close(o["center_local_mm"],p) for p in centers)]
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"hole training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,candidate=candidate,frozen_candidate=pin,
                    training=training,challenge=challenge,counterexamples=mismatches,held=held,
                    qualification="independent unexposed validation required",publication=False,native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["candidate"])==training["frozen_candidate"] and not training["counterexamples"]
            and len(training["training"])==len(training["challenge"])==2,"invalid hole profile training")
    tokens=set()
    for case in training["training"]+training["challenge"]+training["held"]:
        Require(tokens.isdisjoint(case["tokens"]),"overlapping hole evidence");tokens.update(case["tokens"])
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],
                 training_sha256=digest(training),candidate=training["candidate"],excluded_tokens=sorted(tokens),
                 publication=False,qualification="independent unexposed validation required")
    return dict(program=program,sha256=digest(program))


def Project(path,source_pin,program,program_pin,source_build,reader):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json");Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"));import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    from convert.adapters.solidworks import SldprtArchive
    Require(digest(program)==program_pin and program.get("version")==1 and program.get("status")=="training_only" and program.get("publication") is False,"invalid hole program")
    Require(isinstance(source_build,str) and source_build and source_build==program["build"],"working source build differs or is unverified")
    path=Path(path).absolute();raw=ReadBytes(path);Require(sha256(raw).hexdigest()==source_pin,"working source changed")
    resolved=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
    Require("archive:"+source_pin not in program["excluded_tokens"] and "resolved:"+sha256(resolved).hexdigest() not in program["excluded_tokens"],"working source overlaps training evidence")
    try:
        value=Typed(raw);candidate=program["candidate"]
        Require(value["shape"]==candidate["shape"] and any(Close(value["center_local_mm"],p) for p in candidate["centers"]),"hole profile outside observed training scope")
        result=dict(status="provisional",fields=value,center_scope=candidate["center_scope"])
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:result=dict(status="held",reason=str(exc)[:240],fields=None)
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,"working source or reader manifest changed");Worktree(root,reader["revision"])
    return dict(result,source=source_pin,build=source_build,build_basis="caller_asserted",program_sha256=program_pin,publication=False,native_acceptance="not_established")
