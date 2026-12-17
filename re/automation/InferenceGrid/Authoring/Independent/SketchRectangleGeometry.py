# SPDX-License-Identifier: MIT
"""Compare and project typed single-rectangle geometry and support frames."""
import json
import math
import sqlite3
import struct
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from OperationFields import ReadBytes, Require
from ReplayRetained import Candidates, SourceKey
from Records import digest
from SketchCircleGeometry import Close, Vector
from SketchLengthTransfer import Preflight
from SketchOnlyEvidence import TimelineCase
from VerifyRules import CheckFrozen


def Directions(edges):
    result=set()
    for first,last in edges:
        dx,dy=last[0]-first[0],last[1]-first[1]
        length=math.hypot(dx,dy)
        Require(length>0,"degenerate rectangle edge")
        x,y=dx/length,dy/length
        if x < -1e-12 or (abs(x)<=1e-12 and y<0):x,y=-x,-y
        result.add((round(x,12),round(y,12)))
    Require(len(result)==2,"ambiguous rectangle directions")
    return [list(v) for v in sorted(result)]


def Typed(raw):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    Require(len(doc.sketches)==1,"ambiguous typed sketch")
    sketch=doc.sketches[0]
    owners=[o for o in doc.feature_timeline if o.sketch_id==sketch.id and o.attributes.get("native_type")=="Sketch"]
    Require(len(owners)==1 and not owners[0].suppressed and
            owners[0].attributes.get("native_object_id")==sketch.attributes.get("native_object_id"),"ambiguous typed owner")
    native_class=getattr(owners[0].definition,"object_data",{}).get("native_class")
    Require(isinstance(native_class,str) and bool(native_class),"missing typed owner class")
    entities=[e for e in sketch.entities if not e.construction]
    Require(len(entities)==4 and all(e.kind.value=="line" for e in entities),"not a four-edge typed rectangle")
    edges=[];vertices=[];pairs=[]
    def vertex(point):
        xy=[point.x,point.y]
        Require(all(type(v) in (int,float) and math.isfinite(v) for v in xy),"invalid rectangle vertex")
        for i,existing in enumerate(vertices):
            if Close(xy,existing):return i
        vertices.append(xy)
        return len(vertices)-1
    for entity in entities:
        first=vertex(entity.geometry.start);last=vertex(entity.geometry.end)
        Require(first!=last,"degenerate rectangle edge")
        pair=tuple(sorted((first,last)))
        Require(pair not in pairs,"duplicate rectangle edge")
        pairs.append(pair);edges.append((vertices[first],vertices[last]))
    Require(len(vertices)==4 and all(sum(i in p for p in pairs)==2 for i in range(4)),"rectangle is not a single closed cycle")
    lengths=[]
    for i in range(4):
        incident=[pair for pair in pairs if i in pair]
        vectors=[]
        for pair in incident:
            other=pair[1] if pair[0]==i else pair[0]
            vectors.append([vertices[other][j]-vertices[i][j] for j in range(2)])
        Require(abs(sum(a*b for a,b in zip(*vectors)))<=1e-10*math.hypot(*vectors[0])*math.hypot(*vectors[1]),
                "rectangle edges are not orthogonal")
    for first,last in edges:lengths.append(math.dist(first,last))
    Require(all(math.isfinite(x) and x>0 for x in lengths),"invalid rectangle edges")
    parameters={p.id:p for p in doc.parameters}
    Require(len(parameters)==len(doc.parameters) and len(sketch.parameter_ids)==2,"ambiguous rectangle parameters")
    archive=SldprtArchive.from_bytes(raw);fields=[]
    for parameter_id in sketch.parameter_ids:
        parameter=parameters[parameter_id];attrs=parameter.attributes;state=attrs.get("native_role")
        Require(attrs.get("dimension_kind")=="length" and attrs.get("native_unit")=="m"
                and state in ("native","unresolved") and not attrs.get("native_operands") and not attrs.get("equation_source"),
                "unsupported or reference rectangle scalar")
        if state=="native":
            spans=[s for s in (parameter.provenance.spans if parameter.provenance else ()) if s.record_kind=="dimension-scalar" and s.length==8]
            Require(len(spans)==1,"ambiguous rectangle scalar")
            stream,offset,value=spans[0].stream,spans[0].offset,attrs.get("native_value")
        else:
            spans=[s for s in (sketch.provenance.spans if sketch.provenance else ())
                   if s.record_kind=="sketch-record" and s.stream=="Contents/Config-0-ResolvedFeatures"]
            Require(len(spans)==1 and spans[0].stream in archive.streams,"ambiguous rectangle owner span")
            span=spans[0];data=archive.streams[span.stream]
            Require(0<=span.offset<span.offset+span.length<=len(data),"invalid rectangle owner span")
            candidates=[v for v in ParseScalars(data,ParseNames(data)) if v.name==parameter.name and v.role=="native"
                        and v.object_id is not None and span.offset<v.name_offset<v.value_offset<=span.offset+span.length-8]
            Require(len(candidates)==1,"ambiguous rectangle owner scalar")
            stream,offset,value=span.stream,candidates[0].value_offset,candidates[0].value
        Require(type(value) in (int,float) and math.isfinite(value) and value>0 and stream in archive.streams
                and 0<=offset<=len(archive.streams[stream])-8 and struct.unpack_from("<d",archive.streams[stream],offset)[0]==value,
                "rectangle scalar bytes differ")
        fields.append(dict(parameter=parameter.id,name=parameter.name,value_m=value,stream=stream,offset=offset,reader_state=state))
    Require(len({f["name"] for f in fields})==2,"duplicate rectangle parameter names")
    expected=sorted([f["value_m"]*1000 for f in fields]*2)
    Require(Close(sorted(lengths),expected),"rectangle edge lengths differ from typed dimensions")
    planes=[p for p in doc.support_planes if p.id==sketch.support_plane_id]
    Require(len(planes)==1 and planes[0].transform is not None and sketch.attributes.get("support_plane_native_id") is not None
            and sketch.attributes.get("support_plane_native_id")==planes[0].attributes.get("native_object_id"),"support plane binding is ambiguous")
    plane=planes[0];frame=plane.transform
    origin=Vector(frame.origin);x=Vector(frame.x_axis);y=Vector(frame.y_axis);normal=Vector(frame.z_axis)
    Require(all(all(type(v) in (int,float) and math.isfinite(v) for v in vector) for vector in (origin,x,y,normal)),"invalid support frame")
    Require(all(math.isclose(sum(v*v for v in axis),1,rel_tol=1e-10,abs_tol=1e-10) for axis in (x,y,normal))
            and all(abs(sum(a*b for a,b in zip(u,v,strict=True)))<=1e-10 for u,v in ((x,y),(x,normal),(y,normal))),"non-orthonormal support frame")
    world=lambda p:[origin[i]+p[0]*x[i]+p[1]*y[i] for i in range(3)]
    world_edges=[[world(a),world(b)] for a,b in edges]
    local_center=[sum(p[i] for p in vertices)/4 for i in range(2)]
    return dict(shape=[native_class,"rectangle",sorted(f["name"] for f in fields)],owner=sketch.id,support=plane.id,
                support_name=plane.name,fields=fields,vertices_local_mm=vertices,edges_world_mm=world_edges,
                center_local_mm=local_center,center_world_mm=world(local_center),area_mm2=expected[0]*expected[2],
                directions=Directions(edges),origin_vertex=any(Close(p,[0,0]) for p in vertices),
                frame=dict(origin=origin,x_axis=x,y_axis=y,normal=normal))


def Observe(case,build):
    observations=[]
    for sample in case["samples"]:
        Require(sample["build"]==build,"different native build")
        typed=Typed(sample["raw"])
        sketches=sample["native"]["sketches"]
        Require(len(sketches)==1,"ambiguous native sketch")
        native=sketches[0]
        features=[f for f in sample["native"]["feature_tree"] if f["type"]=="ProfileFeature" and f["name"]==native["name"]]
        planes=[f for f in sample["native"]["feature_tree"] if f["type"]=="RefPlane" and f["name"]==native["support_name"]]
        Require(len(features)==len(planes)==1 and native["support_name"]==typed["support_name"]
                and not any(f[k] for f in features+planes for k in ("suppressed","error_code","warning")),"native support or sketch differs")
        dimensions=features[0]["dimensions"]
        Require(len(dimensions)==2 and all(d["driven_state"]==2 for d in dimensions),"ambiguous native drivers")
        for field in typed["fields"]:
            matches=[d for d in dimensions if d["name"]==field["name"]]
            Require(len(matches)==1 and math.isclose(matches[0]["system_value"],field["value_m"],rel_tol=1e-10,abs_tol=1e-12),"native rectangle driver differs")
        t=native["model_to_sketch_transform"]
        Require(len(t)==16 and all(type(v) in (int,float) and math.isfinite(v) for v in t)
                and math.isclose(t[12],1,rel_tol=1e-10,abs_tol=1e-10)
                and all(math.isclose(v,0,abs_tol=1e-12) for v in t[13:]),"unsupported native frame")
        axes=[[t[i],t[3+i],t[6+i]] for i in range(3)]
        native_origin=[-1000*sum(t[9+j]*axes[j][i] for j in range(3)) for i in range(3)]
        frame=typed["frame"]
        Require(Close(frame["origin"],native_origin) and all(Close(a,b) for a,b in zip((frame["x_axis"],frame["y_axis"],frame["normal"]),axes,strict=True))
                and Close(typed["center_world_mm"],native["section_center_world_mm"])
                and math.isclose(typed["area_mm2"],native["section_area_mm2"],rel_tol=1e-10,abs_tol=1e-8),"native rectangle frame or area differs")
        edges=[e for e in native["entities"] if not e["construction"]]
        Require(len(edges)==4 and all(e["type"]==0 for e in edges),"native rectangle edges differ")
        unmatched=list(edges)
        for first,last in typed["edges_world_mm"]:
            matches=[e for e in unmatched if (Close(first,e["start_world_mm"]) and Close(last,e["end_world_mm"]))
                     or (Close(first,e["end_world_mm"]) and Close(last,e["start_world_mm"]))]
            Require(len(matches)==1,"native rectangle edge ambiguous")
            unmatched.remove(matches[0])
        observations.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],**typed))
    Require(all(len({next(f["value_m"] for f in o["fields"] if f["name"]==name) for o in observations})>=2
                for name in observations[0]["shape"][2]),"rectangle controls lack independent dimension edits")
    return dict(source=case["source"],tokens=case["tokens"],observations=observations)


def Learn(store_path,baseline,build):
    store=Path(store_path).absolute()
    Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        exposure_tokens=frozenset(r[0] for r in db.execute(
            "select token from exposure group by token having min(owner)='training' and max(owner)='training'"))
        found=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(found is not None,"unknown frozen registry")
        record=json.loads(found[0]);Require(digest(record)==baseline,"changed frozen registry")
        CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(reader))
        import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader),"wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None)
        rows=sorted((r for group in groups.values() for r in group if r[2]["case"]["recipe"]=="P01"),key=lambda r:tuple(SourceKey(r)))
        seen=set();selected=[];checkpoint_index={};skipped=0
        for row in rows:
            try:
                case=Preflight(db,row,observe=TimelineCase,checkpoint_index=checkpoint_index,training=exposure_tokens)
                Require(seen.isdisjoint(case["tokens"]),"overlapping rectangle evidence")
                seen.update(case["tokens"]);selected.append(case)
                if len(selected)==2:break
            except (ValueError,TypeError,KeyError,OSError):skipped+=1
        Require(len(selected)==2,"insufficient rectangle training controls")
        training=[Observe(case,build) for case in selected]
        shape=training[0]["observations"][0]["shape"]
        Require(all(o["shape"]==shape for case in training for o in case["observations"]),"inconsistent typed rectangle shape")
        frames=[];directions=[]
        for case in training:
            for observation in case["observations"]:
                if observation["frame"] not in frames:frames.append(observation["frame"])
                if observation["directions"] not in directions:directions.append(observation["directions"])
        stream_map={name:sorted({f["stream"] for case in training for o in case["observations"] for f in o["fields"] if f["name"]==name})
                    for name in shape[2]}
        candidate=dict(shape=shape,fields=["dimensions","vertices_local_mm","edges_world_mm","center_local_mm","center_world_mm","area_mm2","support"],
                       status="training_candidate",training_streams=stream_map,training_frames=frames,training_directions=directions,
                       origin_vertex=all(o["origin_vertex"] for case in training for o in case["observations"]))
        frozen=digest(candidate)
        challenges=[]
        for row in rows:
            if any(list(SourceKey(row))==case["source"] for case in selected):continue
            try:
                case=Preflight(db,row,observe=TimelineCase,checkpoint_index=checkpoint_index,training=exposure_tokens)
                Require(seen.isdisjoint(case["tokens"]),"overlapping rectangle evidence")
                seen.update(case["tokens"]);challenges.append(case)
                if len(challenges)==2:break
            except (ValueError,TypeError,KeyError,OSError):skipped+=1
        Require(len(challenges)==2 and digest(candidate)==frozen,"insufficient frozen rectangle challenge controls")
        challenge=[Observe(case,build) for case in challenges]
        mismatches=[o for case in challenge for o in case["observations"] if o["shape"]!=shape]
        frames_seen={tuple(o["frame"]["normal"]) for case in training+challenge for o in case["observations"]}
        CheckFrozen(record)
        Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"rectangle training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,recipe="P01",candidate=candidate,
                    frozen_candidate=frozen,training=training,challenge=challenge,counterexamples=mismatches,
                    support_normal_variation=len(frames_seen),skipped=skipped,
                    qualification="independent unexposed validation required",publication=False,
                    native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["candidate"])==training["frozen_candidate"] and not training["counterexamples"]
            and len(training["training"])==len(training["challenge"])==2,"invalid rectangle training")
    candidate=training["candidate"]
    Require(candidate["status"]=="training_candidate" and candidate["origin_vertex"] is True
            and candidate["training_frames"] and candidate["training_directions"],"unsupported rectangle training scope")
    tokens=set()
    for role in ("training","challenge"):
        for case in training[role]:
            Require(case["observations"] and tokens.isdisjoint(case["tokens"]),"overlapping rectangle evidence")
            tokens.update(case["tokens"])
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],
                 training_sha256=digest(training),candidate=candidate,excluded_tokens=sorted(tokens),
                 publication=False,qualification="independent unexposed validation required")
    return dict(program=program,sha256=digest(program))


def Project(path,source_pin,program,program_pin,source_build,reader):
    from ProgressCapture import Worktree
    root=Path(reader["root"]).resolve(strict=True);Worktree(root,reader["revision"])
    manifest=ReadBytes(root/"re/automation/Corpus.json")
    Require(sha256(manifest).hexdigest()==reader["manifest_sha256"],"working reader manifest changed")
    sys.path.insert(0,str(root/"src"))
    import convert
    Require(Path(convert.__file__).resolve().is_relative_to(root/"src"),"wrong working reader")
    from convert.adapters.solidworks import SldprtArchive
    Require(digest(program)==program_pin and program.get("version")==1 and program.get("status")=="training_only"
            and program.get("publication") is False,"invalid rectangle program")
    Require(isinstance(source_build,str) and source_build and source_build==program["build"],"working source build differs or is unverified")
    path=Path(path).absolute();raw=ReadBytes(path)
    Require(sha256(raw).hexdigest()==source_pin,"working source changed")
    streams=SldprtArchive.from_bytes(raw).streams
    resolved=streams["Contents/Config-0-ResolvedFeatures"];excluded=set(program["excluded_tokens"])
    Require("archive:"+source_pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,"working source overlaps training evidence")
    try:
        typed=Typed(raw);candidate=program["candidate"]
        Require(typed["shape"]==candidate["shape"] and candidate["origin_vertex"] is True and typed["origin_vertex"],"rectangle owner or anchor outside training scope")
        Require(typed["directions"] in candidate["training_directions"],"rectangle directions outside training scope")
        Require(all(f["stream"] in candidate["training_streams"][f["name"]] for f in typed["fields"]),"rectangle scalar stream outside training")
        Require(any(all(Close(typed["frame"][key],frame[key]) for key in ("origin","x_axis","y_axis","normal"))
                    for frame in candidate["training_frames"]),"rectangle support frame outside training scope")
        result=dict(status="provisional",fields=typed,driver_status="unverified")
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        result=dict(status="held",reason=str(exc)[:240],fields=None)
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,"working source or reader manifest changed")
    Worktree(root,reader["revision"])
    return dict(result,source=source_pin,build=source_build,build_basis="caller_asserted",program_sha256=program_pin,
                publication=False,native_acceptance="not_established")
