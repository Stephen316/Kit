# SPDX-License-Identifier: MIT
"""Preserve typed boss and face-cut rectangle owners and their constraints."""
import json
import math
import sqlite3
import struct
import sys
from collections import Counter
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


def Spans(provenance):
    return [dict(stream=s.stream,offset=s.offset,length=s.length,record_kind=s.record_kind)
            for s in (provenance.spans if provenance else ())]


def Owner(raw,doc,sketch,streams):
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    steps=[f for f in doc.feature_timeline if f.sketch_id==sketch.id and f.attributes.get("native_type")=="Sketch"]
    Require(len(steps)==1 and not steps[0].suppressed and steps[0].attributes.get("native_object_id")==sketch.attributes.get("native_object_id"),"ambiguous typed sketch owner")
    owner_class=getattr(steps[0].definition,"object_data",{}).get("native_class") or ""
    lines=[e for e in sketch.entities if not e.construction and e.kind.value=="line"]
    Require(len(lines)==4 and all(e.kind.value in ("line","point") for e in sketch.entities),"unsupported rectangle geometry")
    vertices=[];pairs=[];edges=[]
    def vertex(point):
        xy=[point.x,point.y]
        Require(all(type(v) in (int,float) and math.isfinite(v) for v in xy),"invalid rectangle vertex")
        for i,other in enumerate(vertices):
            if Close(xy,other):return i
        vertices.append(xy);return len(vertices)-1
    for line in lines:
        a=vertex(line.geometry.start);b=vertex(line.geometry.end);pair=tuple(sorted((a,b)))
        Require(a!=b and pair not in pairs,"ambiguous rectangle edges")
        pairs.append(pair);edges.append((vertices[a],vertices[b]))
    Require(len(vertices)==4 and all(sum(i in p for p in pairs)==2 for i in range(4)),"rectangle is not a closed cycle")
    for i in range(4):
        incident=[pair for pair in pairs if i in pair];vectors=[]
        for pair in incident:
            other=pair[1] if pair[0]==i else pair[0]
            vectors.append([vertices[other][j]-vertices[i][j] for j in range(2)])
        Require(abs(sum(a*b for a,b in zip(*vectors)))<=1e-10*math.hypot(*vectors[0])*math.hypot(*vectors[1]),"rectangle is not orthogonal")
    lengths=[math.dist(a,b) for a,b in edges]
    Require(all(math.isfinite(v) and v>0 for v in lengths),"invalid rectangle lengths")
    params={p.id:p for p in doc.parameters};Require(len(params)==len(doc.parameters),"duplicate parameter identity")
    entity_ids={e.id for e in sketch.entities};Require(len(entity_ids)==len(sketch.entities),"duplicate entity identity")
    entities=[]
    for entity in sketch.entities:
        geometry=entity.geometry
        if entity.kind.value=="line":
            value=dict(start=[geometry.start.x,geometry.start.y],end=[geometry.end.x,geometry.end.y])
        else:
            value=dict(point=[geometry.point.x,geometry.point.y])
        entities.append(dict(id=entity.id,kind=entity.kind.value,construction=entity.construction,geometry=value,
                             native_segment_id=entity.attributes.get("native_segment_id"),
                             native_point_id=entity.attributes.get("native_point_id"),
                             attributes=dict(entity.attributes),provenance=Spans(entity.provenance)))
    constraints=[]
    for constraint in sketch.constraints:
        refs=[dict(entity=r.entity_id,point=r.point) for r in constraint.references]
        Require(all(r["entity"] in entity_ids for r in refs),"constraint reference leaves sketch")
        constraints.append(dict(id=constraint.id,kind=constraint.kind,references=refs,parameter=constraint.parameter_id,
                                driving=constraint.driving,suppressed=constraint.suppressed,
                                native_code=constraint.attributes.get("native_code"),
                                inferred=bool(constraint.attributes.get("inferred",False)),
                                attributes=dict(constraint.attributes),provenance=Spans(constraint.provenance)))
    fields=[]
    for parameter_id in sketch.parameter_ids:
        parameter=params[parameter_id];attrs=parameter.attributes
        links=[c for c in constraints if c["parameter"]==parameter_id and not c["suppressed"]]
        Require(len(links)==1 and type(links[0]["driving"]) is bool,"ambiguous dimension constraint")
        state=attrs.get("native_role")
        Require(attrs.get("dimension_kind")=="length" and attrs.get("native_unit")=="m" and state in ("native","unresolved"),"unsupported rectangle dimension")
        if state=="native":
            spans=[s for s in (parameter.provenance.spans if parameter.provenance else ()) if s.record_kind=="dimension-scalar" and s.length==8]
            Require(len(spans)==1,"ambiguous dimension scalar")
            stream,offset,value=spans[0].stream,spans[0].offset,attrs.get("native_value")
        else:
            spans=[s for s in (sketch.provenance.spans if sketch.provenance else ())
                   if s.record_kind=="sketch-record" and s.stream=="Contents/Config-0-ResolvedFeatures"]
            Require(len(spans)==1 and spans[0].stream in streams,"ambiguous sketch record")
            span=spans[0];data=streams[span.stream]
            Require(0<=span.offset<span.offset+span.length<=len(data),"invalid sketch record")
            candidates=[v for v in ParseScalars(data,ParseNames(data)) if v.name==parameter.name and v.role=="native" and v.object_id is not None
                        and span.offset<v.name_offset<v.value_offset<=span.offset+span.length-8]
            Require(len(candidates)==1,"ambiguous owner scalar")
            stream,offset,value=span.stream,candidates[0].value_offset,candidates[0].value
        Require(type(value) in (int,float) and math.isfinite(value) and stream in streams and 0<=offset<=len(streams[stream])-8
                and struct.unpack_from("<d",streams[stream],offset)[0]==value,"dimension bytes differ")
        fields.append(dict(parameter=parameter_id,name=parameter.name,value_m=value,driving=links[0]["driving"],
                           equation=attrs.get("equation_source"),stream=stream,offset=offset,reader_state=state,
                           attributes=dict(attrs),provenance=Spans(parameter.provenance)))
    Require(len({f["name"] for f in fields})==len(fields) and sum(f["driving"] for f in fields)==2,"unsupported dimension roster")
    expected=sorted([f["value_m"]*1000 for f in fields if f["driving"]]*2)
    Require(Close(sorted(lengths),expected),"rectangle edges differ from driving lengths")
    planes=[p for p in doc.support_planes if p.id==sketch.support_plane_id]
    Require(len(planes)==1 and planes[0].transform is not None,"ambiguous typed support")
    plane=planes[0];selection=None
    if plane.support_selection_id:
        options=[s for s in doc.selections if s.id==plane.support_selection_id]
        Require(len(options)==1 and options[0].query.get("kind")=="historical_face_occurrence"
                and options[0].query.get("role")=="sketch_support","ambiguous face support selection")
        selected=options[0]
        Require(len(selected.path)==1 and selected.path[0].entity_kind=="feature","ambiguous support face path")
        parent=[f for f in doc.feature_timeline if f.id==selected.path[0].entity_id]
        Require(len(parent)==1 and parent[0].attributes.get("native_object_id")==selected.query.get("native_source_id")
                and parent[0].attributes.get("native_type")=="Extrusion","support face owner differs")
        selection=dict(id=selected.id,owner=parent[0].id,subelement=selected.path[0].subelement,
                       occurrence=selected.query.get("native_occurrence"),native_source_id=selected.query.get("native_source_id"),
                       query=dict(selected.query),point=Vector(selected.point) if selected.point is not None else None,
                       provenance=Spans(selected.provenance))
        mode="face"
    else:
        Require(sketch.attributes.get("support_plane_native_id") is not None
                and sketch.attributes.get("support_plane_native_id")==plane.attributes.get("native_object_id"),"principal support identity differs")
        mode="plane"
    frame=plane.transform;origin=Vector(frame.origin);x=Vector(frame.x_axis);y=Vector(frame.y_axis);normal=Vector(frame.z_axis)
    Require(all(all(type(v) in (int,float) and math.isfinite(v) for v in vector) for vector in (origin,x,y,normal)),"invalid support frame")
    Require(all(math.isclose(sum(v*v for v in axis),1,rel_tol=1e-10,abs_tol=1e-10) for axis in (x,y,normal))
            and all(abs(sum(a*b for a,b in zip(u,v,strict=True)))<=1e-10 for u,v in ((x,y),(x,normal),(y,normal))),"non-orthonormal support frame")
    world=lambda p:[origin[i]+p[0]*x[i]+p[1]*y[i] for i in range(3)]
    center=[sum(p[i] for p in vertices)/4 for i in range(2)]
    shape=[owner_class,"rectangle",mode,sorted([[f["name"],f["driving"]] for f in fields])]
    return dict(shape=shape,owner=sketch.id,support=plane.id,support_name=plane.name,support_selection=selection,
                support_provenance=Spans(plane.provenance),sketch_provenance=Spans(sketch.provenance),fields=fields,entities=entities,constraints=constraints,vertices_local_mm=vertices,edges_world_mm=[[world(a),world(b)] for a,b in edges],
                center_world_mm=world(center),area_mm2=expected[0]*expected[2],directions=Directions(edges),
                frame=dict(origin=origin,x_axis=x,y_axis=y,normal=normal))


def Typed(raw):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    Require(len(doc.sketches) in (1,2),"unsupported sketch count")
    boss=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Extrusion"
          and f.attributes.get("family_code")==320 and f.attributes.get("operation_code")==0
          and f.attributes.get("termination_code")==0]
    cut=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Extrusion"
         and f.attributes.get("family_code")==458 and f.attributes.get("operation_code")==2
         and f.attributes.get("termination_code") in (0,1)]
    extrusions=[f for f in doc.feature_timeline if f.attributes.get("native_type")=="Extrusion"]
    Require(len(boss)==1 and len(extrusions)==len(boss)+len(cut)
            and ((len(doc.sketches)==1 and not cut) or (len(doc.sketches)==2 and len(cut)==1)),
            "source is outside the boss-and-cut scope")
    context="P03" if len(doc.sketches)==1 else "P04"
    streams=SldprtArchive.from_bytes(raw).streams
    owners=[Owner(raw,doc,sketch,streams) for sketch in doc.sketches]
    Require({o["shape"][2] for o in owners}==({"plane"} if context=="P03" else {"plane","face"}),
            "ambiguous support roles")
    plane_owner=next(o for o in owners if o["shape"][2]=="plane")
    Require(boss[0].sketch_id==plane_owner["owner"],"boss sketch linkage differs")
    if context=="P04":
        face_owner=next(o for o in owners if o["shape"][2]=="face")
        Require(cut[0].sketch_id==face_owner["owner"] and face_owner["support_selection"]["owner"]==boss[0].id,
                "cut sketch or supporting boss linkage differs")
    for owner in owners:owner["context"]=context
    return owners


def Observe(case,build):
    observations=[]
    for sample in case["samples"]:
        Require(sample["build"]==build,"different native build")
        typed=Typed(sample["raw"])
        Require(len(typed)==len(sample["native"]["sketches"]) and all(o["context"]==case["case"]["recipe"] for o in typed),
                "native sketch roster or recipe differs")
        for owner in typed:
            native_sketches=[s for s in sample["native"]["sketches"]
                             if (s["support_type"]==2)==(owner["shape"][2]=="face")]
            Require(len(native_sketches)==1,"ambiguous native sketch support")
            native=native_sketches[0]
            Require(owner["shape"][2]=="face" or native["support_type"]==4,"unsupported native sketch support")
            features=[f for f in sample["native"]["feature_tree"] if f["type"]=="ProfileFeature" and f["name"]==native["name"]]
            Require(len(features)==1,"ambiguous native sketch owner")
            feature=features[0]
            Require(not any(feature[k] for k in ("suppressed","error_code","warning")) and
                    (owner["shape"][2]=="face" or native["support_name"]==owner["support_name"]),"native support differs")
            for field in owner["fields"]:
                dims=[d for d in feature["dimensions"] if d["name"]==field["name"]]
                Require(len(dims)==1 and dims[0]["driven_state"]==(2 if field["driving"] else 1)
                        and math.isclose(dims[0]["system_value"],field["value_m"],rel_tol=1e-10,abs_tol=1e-12),"native dimension role or value differs")
            Require(len(feature["dimensions"])==len(owner["fields"]),"native dimension roster differs")
            codes=Counter(c["native_code"] for c in owner["constraints"] if c["native_code"] is not None and not c["inferred"])
            Require(codes==Counter(r["type"] for r in native["relations"]),"native relation roster differs")
            t=native["model_to_sketch_transform"]
            Require(len(t)==16 and all(type(v) in (int,float) and math.isfinite(v) for v in t)
                    and math.isclose(t[12],1,rel_tol=1e-10,abs_tol=1e-10)
                    and all(math.isclose(v,0,abs_tol=1e-12) for v in t[13:]),"unsupported native frame")
            axes=[[t[i],t[3+i],t[6+i]] for i in range(3)]
            native_origin=[-1000*sum(t[9+j]*axes[j][i] for j in range(3)) for i in range(3)]
            frame=owner["frame"]
            Require(Close(frame["origin"],native_origin) and all(Close(a,b) for a,b in zip((frame["x_axis"],frame["y_axis"],frame["normal"]),axes,strict=True))
                    and Close(owner["center_world_mm"],native["section_center_world_mm"])
                    and math.isclose(owner["area_mm2"],native["section_area_mm2"],rel_tol=1e-10,abs_tol=1e-8),"native support frame or area differs")
            remaining=[e for e in native["entities"] if not e["construction"]]
            Require(len(remaining)==4 and all(e["type"]==0 for e in remaining),"native rectangle edges differ")
            for first,last in owner["edges_world_mm"]:
                matches=[e for e in remaining if (Close(first,e["start_world_mm"]) and Close(last,e["end_world_mm"]))
                         or (Close(first,e["end_world_mm"]) and Close(last,e["start_world_mm"]))]
                Require(len(matches)==1,"native rectangle edge ambiguous")
                remaining.remove(matches[0])
            face_status="not_applicable";face_receipt=None
            if owner["shape"][2]=="face":
                face_status="not_established"
                receipt=native.get("support_face_owner")
                if receipt is not None:
                    Require(isinstance(receipt,dict) and receipt.get("status") in ("measured","held"),
                            "native face owner receipt is contradictory or malformed")
                    if receipt["status"]=="measured":
                        Require("archive:"+sample["source"] in case["tokens"] and
                                "checkpoint:"+sample["checkpoint"] in case["tokens"],
                                "native face owner source or checkpoint is not bound")
                        from SketchFaceOwnerEvidence import Compare
                        face_receipt=Compare(sample)
                        Require(face_receipt.get("status")=="matched" and face_receipt.get("sketch")==owner["owner"]
                                and face_receipt.get("owner")==owner["support_selection"]["owner"],
                                "native face owner receipt contradicts typed selection")
                        face_receipt["build"]=build
                        face_status="matched_source_receipt"
            observations.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],**owner,
                                     face_owner_native_status=face_status,face_owner_receipt=face_receipt))
    return dict(source=case["source"],tokens=case["tokens"],observations=observations)


def Signature(owner):
    names={f["parameter"]:f["name"] for f in owner["fields"]}
    signature=[]
    for c in owner["constraints"]:
        if c["inferred"]:continue
        if c["parameter"] is not None:
            Require(c["parameter"] in names,"constraint parameter leaves owner")
            signature.append(["parameter",c["driving"],names[c["parameter"]]])
        else:
            signature.append(["relation",c["kind"],c["native_code"]])
    return sorted(signature,key=lambda x:json.dumps(x,sort_keys=True))


def Learn(store_path,baseline,build):
    store=Path(store_path).absolute();Require(store.resolve(strict=True)==store,"redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
        found=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(found is not None,"unknown frozen registry")
        record=json.loads(found[0]);Require(digest(record)==baseline,"changed frozen registry");CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src";sys.path.insert(0,str(reader))
        import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader),"wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None)
        seen=set();attempted=set();cache={};training={};challenge={};models=[];skipped={};held=[]
        rosters={recipe:sorted((r for g in groups.values() for r in g if r[2]["case"]["recipe"]==recipe),key=lambda r:tuple(SourceKey(r)))
                 for recipe in ("P03","P04")}
        def Select(recipe):
            selected=[]
            for row in rosters[recipe]:
                key=tuple(SourceKey(row))
                if key in attempted:continue
                attempted.add(key)
                try:
                    case=Preflight(db,row,checkpoint_index=cache)
                    if not seen.isdisjoint(case["tokens"]):continue
                    seen.update(case["tokens"])
                    try:observation=Observe(case,build)
                    except (ValueError,TypeError,KeyError,OSError) as exc:
                        reason=str(exc)
                        if "native" in reason.lower():
                            raise RuntimeError("native control counterexample: "+reason[:160]) from exc
                        held.append(dict(recipe=recipe,source=case["source"],tokens=case["tokens"],reason=reason[:180]))
                        continue
                    selected.append(observation)
                    if len(selected)==2:break
                except (ValueError,TypeError,KeyError,OSError):skipped[recipe]+=1
            return selected
        for recipe in ("P03","P04"):
            skipped[recipe]=0
            training[recipe]=Select(recipe)
            Require(len(training[recipe])==2,"insufficient usable training controls for "+recipe)
            shapes=[]
            for observation in training[recipe][0]["observations"]:
                if observation["shape"] not in shapes:shapes.append(observation["shape"])
            for shape in shapes:
                signatures=[]
                for observation in training[recipe][0]["observations"]:
                    signature=Signature(observation)
                    if observation["shape"]==shape and signature not in signatures:signatures.append(signature)
                for signature in signatures:
                    per_case=[[o for o in case["observations"] if o["shape"]==shape and Signature(o)==signature]
                              for case in training[recipe]]
                    if any(not items for items in per_case):continue
                    fields=shape[3];stream_map={name:sorted({f["stream"] for group in per_case for o in group for f in o["fields"] if f["name"]==name}) for name,_ in fields}
                    axes=[];directions=[]
                    for group in per_case:
                        for o in group:
                            frame={key:o["frame"][key] for key in ("x_axis","y_axis","normal")}
                            if frame not in axes:axes.append(frame)
                            if o["directions"] not in directions:directions.append(o["directions"])
                    varying=all(len({f["value_m"] for group in per_case for o in group for f in o["fields"] if f["name"]==name})>=2
                                for name,driving in fields if driving)
                    models.append(dict(recipe=recipe,shape=shape,constraints=signature,streams=stream_map,axes=axes,
                                       directions=directions,status="training_candidate" if varying else "held_unvaried"))
        Require(models,"no typed rectangle candidates")
        frozen=digest(models)
        for recipe in ("P03","P04"):
            Require(digest(models)==frozen,"training candidates changed before challenge")
            challenge[recipe]=Select(recipe)
            Require(len(challenge[recipe])==2,"insufficient usable frozen challenge controls for "+recipe)
        transfer=[];counterexamples=[]
        for model in models:
            if model["status"]!="training_candidate":continue
            per_case=[[o for o in case["observations"] if o["shape"]==model["shape"] and Signature(o)==model["constraints"]]
                      for case in challenge[model["recipe"]]]
            if all(per_case):transfer.append(dict(model=model,observations=per_case,status="training_challenge"))
            else:counterexamples.append(dict(model=model,missing_cases=[i for i,items in enumerate(per_case) if not items]))
        CheckFrozen(record)
        Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"rectangle training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,models=models,frozen_candidates=frozen,
                    training=training,challenge=challenge,transfer=transfer,counterexamples=counterexamples,skipped=skipped,held=held,
                    qualification="independent unexposed validation required",publication=False,native_acceptance="not_established")


def EvidenceDigest(value):
    encoder=json.JSONEncoder(sort_keys=True,separators=(",",":"),allow_nan=False)
    result=sha256()
    for chunk in encoder.iterencode(value):result.update(chunk.encode("utf-8"))
    return result.hexdigest()


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required"
            and digest(training["models"])==training["frozen_candidates"] and not training["counterexamples"],
            "invalid rectangle training")
    models=[]
    for item in training["transfer"]:
        model=item["model"]
        Require(model in training["models"] and model["status"]=="training_candidate"
                and len(item["observations"])==2 and all(item["observations"]),"invalid rectangle challenge")
        models.append(model)
    Require(models,"no challenged rectangle candidates")
    tokens=set()
    for role in ("training","challenge"):
        for cases in training[role].values():
            Require(len(cases)==2,"incomplete rectangle cohort")
            for case in cases:
                Require(tokens.isdisjoint(case["tokens"]),"overlapping rectangle cases")
                tokens.update(case["tokens"])
    for case in training["held"]:
        Require(tokens.isdisjoint(case["tokens"]),"held rectangle evidence overlaps")
        tokens.update(case["tokens"])
    program=dict(version=1,status="training_only",build=training["build"],baseline=training["baseline"],
                 training_sha256=EvidenceDigest(training),models=models,excluded_tokens=sorted(tokens),
                 held_training_count=len(training["held"]),publication=False,
                 qualification="independent unexposed validation required")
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
    streams=SldprtArchive.from_bytes(raw).streams;resolved=streams["Contents/Config-0-ResolvedFeatures"]
    excluded=set(program["excluded_tokens"])
    Require("archive:"+source_pin not in excluded and "resolved:"+sha256(resolved).hexdigest() not in excluded,"working source overlaps training evidence")
    try:
        typed=Typed(raw);owners=[];holds=[]
        for owner in typed:
            matched=[]
            for model in program["models"]:
                if owner["context"]!=model["recipe"] or owner["shape"]!=model["shape"] or Signature(owner)!=model["constraints"]:continue
                if not all(f["stream"] in model["streams"][f["name"]] for f in owner["fields"]):continue
                axes={key:owner["frame"][key] for key in ("x_axis","y_axis","normal")}
                if not any(all(Close(axes[k],frame[k]) for k in axes) for frame in model["axes"]):continue
                if owner["directions"] not in model["directions"]:continue
                matched.append(model)
            if not matched:
                holds.append(dict(owner=owner["owner"],reason="no compatible observed rectangle model"))
                continue
            unique={EvidenceDigest({k:v for k,v in m.items() if k!="recipe"}) for m in matched}
            if len(unique)!=1:
                holds.append(dict(owner=owner["owner"],reason="ambiguous compatible rectangle models"))
                continue
            owners.append(dict(status="provisional",**owner,driver_status="source_typed_unverified",
                               constraint_evidence="source_typed_unverified",
                               face_owner_native_status="not_established" if owner["shape"][2]=="face" else "not_applicable"))
        result=dict(status="provisional" if owners else "held",owners=owners,holds=holds)
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        result=dict(status="held",reason=str(exc)[:240],owners=[],holds=[])
    Require(ReadBytes(path)==raw and ReadBytes(root/"re/automation/Corpus.json")==manifest,"working source or reader manifest changed")
    Worktree(root,reader["revision"])
    return dict(result,source=source_pin,build=source_build,build_basis="caller_asserted",program_sha256=program_pin,
                publication=False,native_acceptance="not_established")
