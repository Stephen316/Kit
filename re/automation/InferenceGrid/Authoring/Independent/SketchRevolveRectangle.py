# SPDX-License-Identifier: MIT
"""Training-only radial rectangle geometry from retained revolve profiles."""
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
from SketchCircleGeometry import Close, Vector
from SketchLengthTransfer import Preflight
from SketchRectangleGeometry import Directions
from VerifyRules import CheckFrozen


def Typed(raw):
    from convert import open_document
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    Require(len(doc.sketches)==1,"ambiguous profile count")
    sketch=doc.sketches[0]
    profile=[f for f in doc.feature_timeline if f.sketch_id==sketch.id and f.attributes.get("native_type")=="Sketch"]
    revolutions=[f for f in doc.feature_timeline if f.sketch_id==sketch.id and f.attributes.get("native_type")=="Revolve"]
    solid_features=[f for f in doc.feature_timeline if f.attributes.get("native_type") in ("Revolve","Extrusion")]
    Require(len(profile)==len(revolutions)==len(solid_features)==1 and not profile[0].suppressed and not revolutions[0].suppressed
            and profile[0].attributes.get("native_object_id")==sketch.attributes.get("native_object_id"),"ambiguous typed revolve profile")
    native_class=getattr(profile[0].definition,"object_data",{}).get("native_class")
    Require(isinstance(native_class,str) and native_class,"missing typed profile class")
    lines=[e for e in sketch.entities if not e.construction]
    Require(len(lines)==4 and all(e.kind.value=="line" for e in lines),"profile is not four typed edges")
    points=[];pairs=[];edges=[]
    def vertex(p):
        xy=[p.x,p.y];Require(all(type(v) in (int,float) and math.isfinite(v) for v in xy),"invalid profile vertex")
        for i,q in enumerate(points):
            if Close(xy,q):return i
        points.append(xy);return len(points)-1
    for e in lines:
        a=vertex(e.geometry.start);b=vertex(e.geometry.end);pair=tuple(sorted((a,b)))
        Require(a!=b and pair not in pairs,"duplicate or degenerate profile edge")
        pairs.append(pair);edges.append((points[a],points[b]))
    Require(len(points)==4 and all(sum(i in p for p in pairs)==2 for i in range(4)),"profile is not one closed cycle")
    for i in range(4):
        incident=[p for p in pairs if i in p];vs=[]
        for pair in incident:
            j=pair[1] if pair[0]==i else pair[0];vs.append([points[j][k]-points[i][k] for k in range(2)])
        Require(abs(sum(a*b for a,b in zip(*vs)))<=1e-10*math.hypot(*vs[0])*math.hypot(*vs[1]),"profile is not orthogonal")
    plane=[p for p in doc.support_planes if p.id==sketch.support_plane_id]
    Require(len(plane)==1 and plane[0].transform is not None and not plane[0].support_selection_id
            and sketch.attributes.get("support_plane_native_id") is not None
            and sketch.attributes.get("support_plane_native_id")==plane[0].attributes.get("native_object_id"),"ambiguous support plane")
    t=plane[0].transform;origin=Vector(t.origin);x=Vector(t.x_axis);y=Vector(t.y_axis);normal=Vector(t.z_axis)
    Require(all(all(type(v) in (int,float) and math.isfinite(v) for v in a) for a in (origin,x,y,normal))
            and all(math.isclose(sum(v*v for v in a),1,rel_tol=1e-10,abs_tol=1e-10) for a in (x,y,normal))
            and all(abs(sum(a*b for a,b in zip(u,v)))<=1e-10 for u,v in ((x,y),(x,normal),(y,normal))),"invalid support frame")
    world=lambda p:[origin[i]+p[0]*x[i]+p[1]*y[i] for i in range(3)]
    center=[sum(p[i] for p in points)/4 for i in range(2)]
    lengths=sorted(math.dist(a,b) for a,b in edges)
    Require(lengths[0]>0 and math.isclose(lengths[0],lengths[1],rel_tol=1e-10,abs_tol=1e-9)
            and math.isclose(lengths[2],lengths[3],rel_tol=1e-10,abs_tol=1e-9),"inconsistent rectangle lengths")
    return dict(shape=[native_class,"radial_rectangle","Revolve"],owner=sketch.id,feature=revolutions[0].id,
                support=plane[0].id,support_name=plane[0].name,vertices_local_mm=points,
                edges_world_mm=[[world(a),world(b)] for a,b in edges],center_local_mm=center,center_world_mm=world(center),
                area_mm2=lengths[0]*lengths[2],directions=Directions(edges),
                frame=dict(origin=origin,x_axis=x,y_axis=y,normal=normal),
                entities=[dict(id=e.id,provenance=[dict(stream=s.stream,offset=s.offset,length=s.length,record_kind=s.record_kind)
                          for s in (e.provenance.spans if e.provenance else ())]) for e in lines])


def Observe(case,build):
    observations=[]
    for sample in case["samples"]:
        Require(sample["build"]==build,"different native build")
        typed=Typed(sample["raw"]); sketches=sample["native"]["sketches"]
        Require(len(sketches)==1,"ambiguous native sketch");native=sketches[0]
        planes=[f for f in sample["native"]["feature_tree"] if f["type"]=="RefPlane" and f["name"]==native["support_name"]]
        profiles=[f for f in sample["native"]["feature_tree"] if f["type"]=="ProfileFeature" and f["name"]==native["name"]]
        Require(native["support_type"]==4 and native["support_name"]==typed["support_name"] and len(planes)==len(profiles)==1
                and not any(f[k] for f in planes+profiles for k in ("suppressed","error_code","warning")),"native profile support differs")
        t=native["model_to_sketch_transform"]
        Require(len(t)==16 and all(type(v) in (int,float) and math.isfinite(v) for v in t)
                and math.isclose(t[12],1,abs_tol=1e-10) and all(math.isclose(v,0,abs_tol=1e-12) for v in t[13:]),"native profile transform unsupported")
        axes=[[t[i],t[3+i],t[6+i]] for i in range(3)]
        origin=[-1000*sum(t[9+j]*axes[j][i] for j in range(3)) for i in range(3)]
        frame=typed["frame"]
        Require(Close(frame["origin"],origin) and all(Close(a,b) for a,b in zip((frame["x_axis"],frame["y_axis"],frame["normal"]),axes))
                and Close(typed["center_world_mm"],native["section_center_world_mm"])
                and math.isclose(typed["area_mm2"],native["section_area_mm2"],rel_tol=1e-10,abs_tol=1e-8),"native profile frame or area differs")
        remaining=[e for e in native["entities"] if not e["construction"]]
        Require(len(remaining)==4 and all(e["type"]==0 for e in remaining),"native profile edge roster differs")
        for a,b in typed["edges_world_mm"]:
            matches=[e for e in remaining if (Close(a,e["start_world_mm"]) and Close(b,e["end_world_mm"])) or (Close(a,e["end_world_mm"]) and Close(b,e["start_world_mm"]))]
            Require(len(matches)==1,"native profile edge ambiguous");remaining.remove(matches[0])
        observations.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],**typed))
    return dict(source=case["source"],tokens=case["tokens"],observations=observations)


def Learn(store_path,baseline,build):
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        tokens=frozenset(r[0] for r in db.execute("select token from exposure group by token having min(owner)='training' and max(owner)='training'"))
        found=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(found is not None,"unknown frozen registry");record=json.loads(found[0])
        Require(digest(record)==baseline,"changed frozen registry");CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(reader))
        import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader),"wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None);recipes=("revolve-midplane","revolve-two-direction")
        roster={recipe:sorted((r for g in groups.values() for r in g if r[2]["case"]["recipe"]==recipe),key=lambda r:tuple(SourceKey(r))) for recipe in recipes}
        seen=set();attempted=set();cache={};skipped=0;held=[]
        def select(recipe):
            nonlocal skipped
            for row in roster[recipe]:
                key=tuple(SourceKey(row))
                if key in attempted:continue
                attempted.add(key)
                try:
                    case=Preflight(db,row,checkpoint_index=cache,training=tokens)
                    if not seen.isdisjoint(case["tokens"]):continue
                    seen.update(case["tokens"])
                    try:return Observe(case,build)
                    except (ValueError,TypeError,KeyError,OSError) as exc:
                        if "native" in str(exc).lower():raise RuntimeError("native control counterexample: "+str(exc)[:160]) from exc
                        held.append(dict(source=case["source"],tokens=case["tokens"],reason=str(exc)[:180]));skipped+=1
                except (ValueError,TypeError,KeyError,OSError):skipped+=1
            raise ValueError("insufficient disjoint training controls for "+recipe)
        training=[select(recipe) for recipe in recipes]
        obs=[o for c in training for o in c["observations"]];shapes={tuple(o["shape"]) for o in obs}
        Require(len(shapes)==1,"inconsistent typed profile shape")
        frames=[];directions=[]
        for o in obs:
            if o["frame"] not in frames:frames.append(o["frame"])
            if o["directions"] not in directions:directions.append(o["directions"])
        Require(all(len({round(o["center_local_mm"][axis],10) for o in obs})>=2 for axis in (0,1)),"training lacks center variation")
        candidate=dict(shape=list(next(iter(shapes))),frames=frames,directions=directions,status="training_candidate",
                       center_scope="varied_on_both_axes",fields=["edges","center","area","support_frame"])
        frozen=digest(candidate);challenge=[select(recipe) for recipe in recipes]
        Require(digest(candidate)==frozen,"profile candidate changed before challenge")
        def compatible(o):
            return o["shape"]==candidate["shape"] and o["directions"] in candidate["directions"] and o["frame"] in candidate["frames"]
        mismatches=[o for c in challenge for o in c["observations"] if not compatible(o)]
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"profile training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,candidate=candidate,frozen_candidate=frozen,
                    training=training,challenge=challenge,counterexamples=mismatches,skipped=skipped,held=held,
                    qualification="independent unexposed validation required",publication=False,native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["candidate"])==training["frozen_candidate"] and not training["counterexamples"]
            and len(training["training"])==len(training["challenge"])==2,"invalid rectangle training")
    tokens=set()
    for role in ("training","challenge"):
        for case in training[role]:
            Require(case["observations"] and tokens.isdisjoint(case["tokens"]),"overlapping profile cases")
            tokens.update(case["tokens"])
    for case in training["held"]:
        Require(tokens.isdisjoint(case["tokens"]),"overlapping held profile evidence")
        tokens.update(case["tokens"])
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
    Require(digest(program)==program_pin and program.get("version")==1 and program.get("status")=="training_only"
            and program.get("publication") is False,"invalid rectangle program")
    Require(isinstance(source_build,str) and source_build and source_build==program["build"],"working source build differs or is unverified")
    path=Path(path).absolute();raw=ReadBytes(path);Require(sha256(raw).hexdigest()==source_pin,"working source changed")
    streams=SldprtArchive.from_bytes(raw).streams;resolved=streams["Contents/Config-0-ResolvedFeatures"]
    Require("archive:"+source_pin not in program["excluded_tokens"] and "resolved:"+sha256(resolved).hexdigest() not in program["excluded_tokens"],"working source overlaps training evidence")
    try:
        typed=Typed(raw);candidate=program["candidate"]
        Require(typed["shape"]==candidate["shape"] and typed["directions"] in candidate["directions"]
                and typed["frame"] in candidate["frames"],"profile outside observed training scope")
        result=dict(status="provisional",fields=typed,center_scope=candidate["center_scope"],axis_status="not_established",dimensions_status="not_established")
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        result=dict(status="held",reason=str(exc)[:240],fields=None)
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,"working source or reader manifest changed")
    Worktree(root,reader["revision"])
    return dict(result,source=source_pin,build=source_build,build_basis="caller_asserted",program_sha256=program_pin,
                publication=False,native_acceptance="not_established")
