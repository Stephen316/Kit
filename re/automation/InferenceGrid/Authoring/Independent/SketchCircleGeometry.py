# SPDX-License-Identifier: MIT
"""Compare and project typed single-circle geometry and support frames."""
import json
import math
import sqlite3
import struct
import sys
from collections.abc import Mapping
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from OperationFields import ReadBytes, Require
from ReplayRetained import Candidates, SourceKey
from Records import digest
from SketchLengthTransfer import Preflight
from SketchOnlyEvidence import TimelineCase
from VerifyRules import CheckFrozen


def Vector(v):
    return [v.x,v.y,v.z]


def Close(a,b):
    return len(a)==len(b) and all(math.isfinite(x) and math.isfinite(y)
                                  and math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-9) for x,y in zip(a,b,strict=True))


def Typed(raw, require_operand=False):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    Require(len(doc.sketches)==1, "ambiguous typed sketch")
    sketch=doc.sketches[0]
    owners=[o for o in doc.feature_timeline if o.sketch_id==sketch.id and o.attributes.get("native_type")=="Sketch"]
    Require(len(owners)==1 and not owners[0].suppressed and
            owners[0].attributes.get("native_object_id")==sketch.attributes.get("native_object_id"), "ambiguous typed owner")
    native_class=getattr(owners[0].definition,"object_data",{}).get("native_class")
    Require(isinstance(native_class,str) and bool(native_class), "missing typed owner class")
    circles=[e for e in sketch.entities if e.kind.value=="circle" and not e.construction]
    Require(len(circles)==1 and len([e for e in sketch.entities if not e.construction])==1,
            "ambiguous typed circle")
    parameters={p.id:p for p in doc.parameters}
    Require(len(parameters)==len(doc.parameters) and len(sketch.parameter_ids)==1, "ambiguous typed diameter")
    parameter=parameters[sketch.parameter_ids[0]];attrs=parameter.attributes
    Require(attrs.get("dimension_kind")=="diameter" and attrs.get("native_role")=="driving"
            and attrs.get("native_unit")=="m" and not attrs.get("equation_source"), "unsupported typed diameter")
    operands=attrs.get("native_operands") or ()
    Require((not require_operand or bool(operands)) and (not operands or (len(operands)==1
            and isinstance(operands[0],Mapping) and operands[0].get("entity_index") is not None
            and operands[0].get("entity_index")==circles[0].attributes.get("profile_index"))),
            "circle operand is absent or ambiguous")
    owner_spans=[s for s in (sketch.provenance.spans if sketch.provenance else ()) if s.record_kind=="circular-sketch"]
    scalar_spans=[s for s in (parameter.provenance.spans if parameter.provenance else ())
                  if s.record_kind=="sketch-diameter-scalar" and s.length==8]
    Require(len(owner_spans)==len(scalar_spans)==1, "ambiguous circle scalar span")
    owner,scalar=owner_spans[0],scalar_spans[0]
    streams=SldprtArchive.from_bytes(raw).streams
    Require(owner.stream==scalar.stream and owner.stream in streams and 0<=owner.offset<owner.offset+owner.length<=len(streams[owner.stream])
            and owner.offset<=scalar.offset<=owner.offset+owner.length-8
            and (not operands or owner.offset<=operands[0].get("offset",-1)<owner.offset+owner.length),
            "circle scalar leaves owner span")
    circle=circles[0].geometry
    value=attrs.get("native_value");radius=circle.radius;center=[circle.center.x,circle.center.y]
    Require(type(value) in (int,float) and math.isfinite(value) and value>0
            and type(radius) in (int,float) and math.isfinite(radius) and radius>0
            and all(type(v) in (int,float) and math.isfinite(v) for v in center)
            and math.isclose(value,radius*.002,rel_tol=1e-11,abs_tol=1e-13)
            and struct.unpack_from("<d",streams[scalar.stream],scalar.offset)[0]==value,
            "typed diameter and geometry differ")
    planes=[p for p in doc.support_planes if p.id==sketch.support_plane_id]
    Require(len(planes)==1 and planes[0].transform is not None
            and sketch.attributes.get("support_plane_native_id") is not None
            and sketch.attributes.get("support_plane_native_id")==planes[0].attributes.get("native_object_id"),
            "support plane binding is ambiguous")
    plane=planes[0];frame=plane.transform
    origin=Vector(frame.origin);x=Vector(frame.x_axis);y=Vector(frame.y_axis);normal=Vector(frame.z_axis)
    vectors=[origin,x,y,normal]
    Require(all(all(type(v) in (int,float) and math.isfinite(v) for v in vector) for vector in vectors),
            "invalid typed support frame")
    Require(all(math.isclose(sum(v*v for v in axis),1,rel_tol=1e-10,abs_tol=1e-10) for axis in (x,y,normal))
            and all(abs(sum(a*b for a,b in zip(u,v,strict=True)))<=1e-10 for u,v in ((x,y),(x,normal),(y,normal))),
            "non-orthonormal support frame")
    world=[origin[i]+center[0]*x[i]+center[1]*y[i] for i in range(3)]
    return dict(shape=[native_class,"circle","diameter",parameter.name],owner=sketch.id,parameter=parameter.id,
                support=plane.id,support_name=plane.name,diameter_m=value,radius_mm=radius,center_local_mm=center,
                center_world_mm=world,frame=dict(origin=origin,x_axis=x,y_axis=y,normal=normal),
                stream=scalar.stream,offset=scalar.offset,operand_explicit=bool(operands))


def Observe(case, build):
    observations=[]
    for sample in case["samples"]:
        Require(sample["build"]==build, "different native build")
        typed=Typed(sample["raw"])
        sketches=sample["native"]["sketches"]
        Require(len(sketches)==1, "ambiguous native sketch")
        native=sketches[0];entities=[e for e in native["entities"] if not e["construction"]]
        native_planes=[f for f in sample["native"]["feature_tree"]
                       if f["type"]=="RefPlane" and f["name"]==native["support_name"]]
        Require(len(entities)==1 and entities[0]["type"]==1 and native["support_name"]==typed["support_name"]
                and len(native_planes)==1 and not any(native_planes[0][k] for k in ("suppressed","error_code","warning")),
                "native circle or support differs")
        t=native["model_to_sketch_transform"]
        Require(len(t)==16 and all(type(v) in (int,float) and math.isfinite(v) for v in t)
                and math.isclose(t[12],1,rel_tol=1e-10,abs_tol=1e-10)
                and all(math.isclose(v,0,abs_tol=1e-12) for v in t[13:]), "unsupported native frame")
        axes=[[t[i],t[3+i],t[6+i]] for i in range(3)]
        native_origin=[-1000*sum(t[9+j]*axes[j][i] for j in range(3)) for i in range(3)]
        frame=typed["frame"]
        Require(Close(frame["origin"],native_origin) and all(Close(a,b) for a,b in zip(
                    (frame["x_axis"],frame["y_axis"],frame["normal"]),axes,strict=True))
                and Close(typed["center_world_mm"],entities[0]["center_world_mm"])
                and Close(typed["center_world_mm"],native["section_center_world_mm"])
                and math.isclose(typed["radius_mm"],entities[0]["radius_mm"],rel_tol=1e-10,abs_tol=1e-9),
                "native circle frame or geometry differs")
        observations.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],**typed))
    Require(len({o["diameter_m"] for o in observations})>=2, "circle control lacks diameter edit")
    return dict(source=case["source"],tokens=case["tokens"],observations=observations)


def Learn(store_path, baseline, build):
    store=Path(store_path).absolute()
    Require(store.resolve(strict=True)==store, "redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        exposure_tokens=frozenset(r[0] for r in db.execute(
            "select token from exposure group by token having min(owner)='training' and max(owner)='training'"))
        found=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(found is not None, "unknown frozen registry")
        record=json.loads(found[0]);Require(digest(record)==baseline, "changed frozen registry")
        CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(reader))
        import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader), "wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())], "native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None)
        rows=sorted((r for group in groups.values() for r in group if r[2]["case"]["recipe"]=="P02"),key=lambda r:tuple(SourceKey(r)))
        seen=set(); selected=[]; checkpoint_index={};skipped=0
        for row in rows:
            try:
                case=Preflight(db,row,observe=TimelineCase,checkpoint_index=checkpoint_index,training=exposure_tokens)
                Require(seen.isdisjoint(case["tokens"]), "overlapping circle evidence")
                seen.update(case["tokens"]);selected.append(case)
                if len(selected)==2:break
            except (ValueError,TypeError,KeyError,OSError):skipped+=1
        Require(len(selected)==2, "insufficient circle training controls")
        training=[Observe(case,build) for case in selected]
        shapes={tuple(o["shape"]) for case in training for o in case["observations"]}
        Require(len(shapes)==1, "inconsistent typed circle shape")
        training_centers=sorted({tuple(o["center_local_mm"]) for case in training for o in case["observations"]})
        training_frames=[]
        for case in training:
            for observation in case["observations"]:
                frame=observation["frame"]
                if frame not in training_frames:training_frames.append(frame)
        candidate=dict(shape=list(next(iter(shapes))),fields=["diameter_m","radius_mm","center_local_mm","center_world_mm","support"],
                       status="training_candidate",training_streams=sorted({o["stream"] for case in training for o in case["observations"]}),
                       training_centers=[list(center) for center in training_centers],training_frames=training_frames,
                       center_scope="unvaried" if len(training_centers)==1 else "observed_values_only")
        frozen=digest(candidate)
        challenges=[]
        for row in rows:
            if any(list(SourceKey(row))==case["source"] for case in selected):continue
            try:
                case=Preflight(db,row,observe=TimelineCase,checkpoint_index=checkpoint_index,training=exposure_tokens)
                Require(seen.isdisjoint(case["tokens"]), "overlapping circle evidence")
                seen.update(case["tokens"]);challenges.append(case)
                if len(challenges)==2:break
            except (ValueError,TypeError,KeyError,OSError):skipped+=1
        Require(len(challenges)==2 and digest(candidate)==frozen, "insufficient frozen circle challenge controls")
        challenge=[Observe(case,build) for case in challenges]
        mismatches=[o for case in challenge for o in case["observations"] if o["shape"]!=candidate["shape"]]
        centers={tuple(o["center_local_mm"]) for case in training+challenge for o in case["observations"]}
        frames={tuple(o["frame"]["normal"]) for case in training+challenge for o in case["observations"]}
        CheckFrozen(record)
        Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,
                "circle training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,recipe="P02",candidate=candidate,
                    frozen_candidate=frozen,training=training,challenge=challenge,counterexamples=mismatches,
                    center_variation=len(centers),support_normal_variation=len(frames),skipped=skipped,
                    qualification="independent unexposed validation required",publication=False,
                    native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["candidate"])==training["frozen_candidate"] and not training["counterexamples"]
            and len(training["training"])==len(training["challenge"])==2, "invalid circle geometry training")
    candidate=training["candidate"]
    Require(candidate["status"]=="training_candidate" and candidate["training_centers"]
            and candidate["training_frames"], "incomplete circle geometry candidate")
    tokens=set()
    for role in ("training","challenge"):
        for case in training[role]:
            Require(case["observations"] and tokens.isdisjoint(case["tokens"]), "overlapping circle evidence")
            tokens.update(case["tokens"])
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],
                 training_sha256=digest(training),candidate=candidate,excluded_tokens=sorted(tokens),
                 publication=False,qualification="independent unexposed validation required")
    return dict(program=program,sha256=digest(program))


def Project(path, source_pin, program, program_pin, source_build, reader):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True)
    Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json")
    Require(sha256(manifest).hexdigest()==reader["manifest_sha256"], "working reader manifest changed")
    sys.path.insert(0,str(root/"src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"), "wrong working reader")
    from convert.adapters.solidworks import SldprtArchive
    Require(digest(program)==program_pin and program.get("version")==1 and program.get("status")=="training_only"
            and program.get("publication") is False, "invalid circle geometry program")
    Require(isinstance(source_build,str) and source_build and source_build==program["build"], "working source build differs or is unverified")
    path=Path(path).absolute();raw=ReadBytes(path)
    Require(sha256(raw).hexdigest()==source_pin, "working source changed")
    streams=SldprtArchive.from_bytes(raw).streams
    resolved=streams["Contents/Config-0-ResolvedFeatures"]
    excluded=set(program["excluded_tokens"])
    Require("archive:"+source_pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,
            "working source overlaps training evidence")
    try:
        typed=Typed(raw,require_operand=True)
        candidate=program["candidate"]
        Require(typed["shape"]==candidate["shape"] and typed["stream"] in candidate["training_streams"], "circle shape or stream outside training")
        Require(any(Close(typed["center_local_mm"],center) for center in candidate["training_centers"]),
                "circle center outside observed training scope")
        Require(any(all(Close(typed["frame"][key],frame[key]) for key in ("origin","x_axis","y_axis","normal"))
                    for frame in candidate["training_frames"]), "circle support frame outside observed training scope")
        result=dict(status="provisional",fields=typed,center_scope=candidate["center_scope"])
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        result=dict(status="held",reason=str(exc)[:240],fields=None)
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,
            "working source or reader manifest changed")
    Worktree(root,reader["revision"])
    return dict(result,source=source_pin,build=source_build,build_basis="caller_asserted",program_sha256=program_pin,
                publication=False,native_acceptance="not_established")
