# SPDX-License-Identifier: MIT
"""Compare revolve profile construction lines and typed dimension scalars."""
import json
import math
import sqlite3
import struct
from contextlib import closing
from pathlib import Path

from OperationFields import Require
from ReplayRetained import Candidates, SourceKey
from Records import digest
from SketchCircleGeometry import Close
from SketchLengthTransfer import Preflight
import SketchRevolveRectangle as Geometry


def Detail(raw):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames,ParseScalars
    geometry=Geometry.Typed(raw)
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    sketch=doc.sketches[0];lines=[e for e in sketch.entities if e.construction and e.kind.value=="line"]
    Require(len(lines)<=1,"ambiguous typed construction line")
    construction=None
    if lines:
        line=lines[0];frame=geometry["frame"]
        a=[line.geometry.start.x,line.geometry.start.y];b=[line.geometry.end.x,line.geometry.end.y]
        Require(all(type(v) in (int,float) and math.isfinite(v) for v in a+b) and math.dist(a,b)>0,"invalid typed construction line")
        def world(p):return [frame["origin"][i]+p[0]*frame["x_axis"][i]+p[1]*frame["y_axis"][i] for i in range(3)]
        construction=dict(id=line.id,start_local_mm=a,end_local_mm=b,start_world_mm=world(a),end_world_mm=world(b),
                          provenance=[dict(stream=s.stream,offset=s.offset,length=s.length,record_kind=s.record_kind) for s in (line.provenance.spans if line.provenance else ())])
    parameters={p.id:p for p in doc.parameters};Require(len(parameters)==len(doc.parameters) and len(sketch.parameter_ids)==3,"ambiguous profile dimensions")
    streams=SldprtArchive.from_bytes(raw).streams;fields=[]
    for key in sketch.parameter_ids:
        p=parameters[key];attrs=p.attributes
        links=[c for c in sketch.constraints if c.parameter_id==key and not c.suppressed]
        Require(len(links)==1 and links[0].driving is True and attrs.get("dimension_kind")=="length"
                and attrs.get("native_unit")=="m" and attrs.get("native_role") in ("native","unresolved")
                and not attrs.get("native_operands") and not attrs.get("equation_source"),"unsupported profile dimension")
        spans=[s for s in (p.provenance.spans if p.provenance else ()) if s.record_kind=="dimension-scalar" and s.length==8]
        if attrs["native_role"]=="native":
            Require(len(spans)==1,"ambiguous typed scalar span");stream,offset,value=spans[0].stream,spans[0].offset,attrs.get("native_value")
        else:
            spans=[s for s in (sketch.provenance.spans if sketch.provenance else ()) if s.record_kind=="sketch-record" and s.stream in streams]
            Require(len(spans)==1,"ambiguous profile record span");span=spans[0];data=streams[span.stream]
            Require(0<=span.offset<span.offset+span.length<=len(data),"invalid profile record span")
            found=[v for v in ParseScalars(data,ParseNames(data)) if v.name==p.name and v.role=="native" and v.object_id is not None
                   and span.offset<v.name_offset<v.value_offset<=span.offset+span.length-8]
            Require(len(found)==1,"ambiguous profile scalar");stream,offset,value=span.stream,found[0].value_offset,found[0].value
        Require(type(value) in (int,float) and math.isfinite(value) and value>0 and stream in streams and 0<=offset<=len(streams[stream])-8
                and struct.unpack_from('<d',streams[stream],offset)[0]==value,"profile scalar bytes differ")
        fields.append(dict(parameter=key,name=p.name,value_m=value,stream=stream,offset=offset,driving=True))
    Require(len({f["name"] for f in fields})==3,"duplicate profile dimensions")
    return dict(construction=construction,dimensions=fields)


def Observe(case,build):
    geometry=Geometry.Observe(case,build);details=[]
    for sample in case["samples"]:
        Require(sample["build"]==build,"different native build");detail=Detail(sample["raw"])
        sketches=sample["native"]["sketches"];Require(len(sketches)==1,"ambiguous native sketch")
        native=sketches[0];features=[f for f in sample["native"]["feature_tree"] if f["type"]=="ProfileFeature" and f["name"]==native["name"]]
        Require(len(features)==1,"native profile owner differs");dims=features[0]["dimensions"]
        Require(len(dims)==3,"native dimension roster differs")
        for f in detail["dimensions"]:
            matches=[d for d in dims if d["name"]==f["name"]]
            Require(len(matches)==1 and matches[0]["driven_state"]==2 and math.isclose(matches[0]["system_value"],f["value_m"],rel_tol=1e-10,abs_tol=1e-12),"native profile dimension differs")
        if detail["construction"] is not None:
            lines=[e for e in native["entities"] if e["construction"] and e["type"]==0]
            Require(len(lines)==1,"ambiguous native construction line")
            a=detail["construction"]["start_world_mm"];b=detail["construction"]["end_world_mm"];line=lines[0]
            Require((Close(a,line["start_world_mm"]) and Close(b,line["end_world_mm"])) or (Close(a,line["end_world_mm"]) and Close(b,line["start_world_mm"])),"native construction line differs")
        details.append(dict(source=sample["source"],checkpoint=sample["checkpoint"],**detail))
    return dict(source=case["source"],tokens=case["tokens"],geometry=geometry,details=details)


def Learn(store_path,baseline,build):
    training=Geometry.Learn(store_path,baseline,build)
    store=Path(store_path).absolute()
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone();frozen=db.execute("SELECT payload FROM frozen WHERE identity=?",(baseline,)).fetchone()
        Require(frozen is not None,"unknown frozen registry");record=json.loads(frozen[0]);Require(digest(record)==baseline,"changed frozen registry")
        from VerifyRules import CheckFrozen
        from OperationFields import ReadBytes
        from hashlib import sha256
        CheckFrozen(record);guard=Path(record["supervisor"]).parent/"Status.json";snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())],"native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None);rows={tuple(SourceKey(r)):r for group in groups.values() for r in group}
        allowed=frozenset(r[0] for r in db.execute("select token from exposure group by token having min(owner)='training' and max(owner)='training'"));cache={}
        def revisit(case):
            key=tuple(case["source"]);Require(key in rows,"missing pinned source")
            bound=Preflight(db,rows[key],checkpoint_index=cache,training=allowed)
            Require(bound["source"]==case["source"] and set(bound["tokens"])==set(case["tokens"]),"training source exposure changed")
            return Observe(bound,build)
        observed=[revisit(c) for c in training["training"]]
        details=[d for c in observed for d in c["details"]]
        names={tuple(sorted(f["name"] for f in d["dimensions"])) for d in details}
        Require(len(names)==1,"inconsistent dimension roster");names=next(iter(names))
        Require(all(len({f["value_m"] for d in details for f in d["dimensions"] if f["name"]==name})>=2 for name in names),"dimension controls lack independent edits")
        fields={name:sorted({f["stream"] for d in details for f in d["dimensions"] if f["name"]==name}) for name in names}
        constructions=[]
        for d in details:
            line=d["construction"]
            if line is not None:
                signature=[line["start_local_mm"],line["end_local_mm"]]
                if signature not in constructions:constructions.append(signature)
        candidate=dict(training["candidate"],dimension_streams=fields,construction_lines=constructions)
        pin=digest(candidate)
        challenge=[revisit(c) for c in training["challenge"]]
        Require(digest(candidate)==pin,"dimension candidate changed before challenge")
        mismatches=[]
        for case in challenge:
            for d in case["details"]:
                line=d["construction"]
                signature=None if line is None else [line["start_local_mm"],line["end_local_mm"]]
                if (signature is not None and signature not in constructions) or {f["name"] for f in d["dimensions"]}!=set(fields) or any(f["stream"] not in fields[f["name"]] for f in d["dimensions"]):mismatches.append(d)
        CheckFrozen(record);Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,"profile training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,geometry=training,candidate=candidate,frozen_candidate=pin,
                    training=observed,challenge=challenge,counterexamples=mismatches,qualification="independent unexposed validation required",
                    publication=False,native_acceptance="not_established")


def FreezeCandidate(training):
    Require(training.get("status")=="training_only" and training.get("publication") is False
            and training.get("qualification")=="independent unexposed validation required" and not training["counterexamples"]
            and digest(training["candidate"])==training["frozen_candidate"] and len(training["training"])==len(training["challenge"])==2,
            "invalid profile dimension training")
    geometry=Geometry.FreezeCandidate(training["geometry"]);program=dict(geometry["program"])
    for role in ("training","challenge"):
        Require(all(a["source"]==b["source"] and set(a["tokens"])==set(b["tokens"])
                    for a,b in zip(training[role],training["geometry"][role],strict=True)),"profile evidence role changed")
    Require(all(training["candidate"].get(k)==v for k,v in training["geometry"]["candidate"].items()),"geometry candidate changed")
    program["candidate"]=training["candidate"];program["training_sha256"]=digest(training)
    return dict(program=program,sha256=digest(program))


def Project(path,source_pin,program,program_pin,source_build,reader):
    result=Geometry.Project(path,source_pin,program,program_pin,source_build,reader)
    if result["status"]!="provisional":return result
    try:
        raw=Path(path).read_bytes();from hashlib import sha256
        Require(sha256(raw).hexdigest()==source_pin,"working source changed")
        detail=Detail(raw);candidate=program["candidate"]
        line=detail["construction"]
        signature=None if line is None else [line["start_local_mm"],line["end_local_mm"]]
        construction_ok=signature is not None and signature in candidate["construction_lines"]
        if not construction_ok:detail["construction"]=None
        fields=candidate["dimension_streams"]
        Require({f["name"] for f in detail["dimensions"]}==set(fields) and all(f["stream"] in fields[f["name"]] for f in detail["dimensions"]),"profile dimensions outside training scope")
        Require(Path(path).read_bytes()==raw,"working source changed")
        result.update(detail=detail,construction_status="provisional" if construction_ok else "held",dimensions_status="provisional",axis_link_status="not_established")
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
        result.update(status="held",reason=str(exc)[:240],detail=None)
    return result
