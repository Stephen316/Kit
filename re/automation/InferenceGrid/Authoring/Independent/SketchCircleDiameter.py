# SPDX-License-Identifier: MIT
"""Fit and challenge typed circle diameter bindings from P02 training controls."""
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
from SketchLengthTransfer import Preflight
from SketchOnlyEvidence import TimelineCase
from VerifyRules import CheckFrozen


def Observe(case, build):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    observations=[]
    for sample in case["samples"]:
        Require(sample["build"]==build, "different native build")
        raw=sample["raw"]
        doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
        Require(len(doc.sketches)==1, "ambiguous decoded circle owner")
        sketch=doc.sketches[0]
        steps=[f for f in doc.feature_timeline if f.sketch_id==sketch.id and f.attributes.get("native_type")=="Sketch"]
        native=[f for f in sample["native"]["feature_tree"] if f["type"]=="ProfileFeature" and f["name"]==sketch.name]
        Require(len(steps)==len(native)==1 and not steps[0].suppressed
                and steps[0].attributes.get("native_object_id")==sketch.attributes.get("native_object_id")
                and getattr(steps[0].definition,"object_data",{}).get("native_class")=="moProfileFeature_c"
                and not any(native[0][k] for k in ("suppressed","error_code","warning")), "ambiguous circle owner")
        circles=[e for e in sketch.entities if e.kind.value=="circle" and not e.construction]
        Require(len(circles)==1 and len([e for e in sketch.entities if not e.construction])==1,
                "circle profile is ambiguous")
        params={p.id:p for p in doc.parameters}
        Require(len(params)==len(doc.parameters) and len(sketch.parameter_ids)==1, "ambiguous circle parameters")
        parameter=params[sketch.parameter_ids[0]]
        attrs=parameter.attributes
        dims=native[0]["dimensions"]
        Require(len(dims)==1 and dims[0]["name"]==parameter.name and dims[0]["driven_state"]==2
                and attrs.get("dimension_kind")=="diameter" and attrs.get("native_role")=="driving"
                and attrs.get("native_unit")=="m" and not attrs.get("equation_source"),
                "not a unique driving diameter")
        operands=attrs.get("native_operands",())
        Require(not operands or (len(operands)==1 and operands[0].get("entity_index") is not None
                and operands[0].get("entity_index")==circles[0].attributes.get("profile_index")),
                "diameter owner reference is ambiguous")
        owner_spans=[s for s in (sketch.provenance.spans if sketch.provenance else ())
                     if s.record_kind=="circular-sketch"]
        scalar_spans=[s for s in (parameter.provenance.spans if parameter.provenance else ())
                      if s.record_kind=="sketch-diameter-scalar" and s.length==8]
        Require(len(owner_spans)==len(scalar_spans)==1, "ambiguous diameter provenance")
        owner,scalar=owner_spans[0],scalar_spans[0]
        streams=SldprtArchive.from_bytes(raw).streams
        Require(owner.stream==scalar.stream and owner.stream in streams and 0<=owner.offset<owner.offset+owner.length<=len(streams[owner.stream])
                and owner.offset<=scalar.offset<=owner.offset+owner.length-8
                and (not operands or owner.offset<=operands[0].get("offset",-1)<owner.offset+owner.length),
                "diameter leaves its owner span")
        value=attrs.get("native_value"); measured=dims[0]["system_value"]
        radius=circles[0].geometry.radius
        Require(type(value) in (int,float) and type(measured) in (int,float) and math.isfinite(value)
                and value>0 and math.isclose(value,measured,rel_tol=1e-11,abs_tol=1e-13)
                and math.isclose(value,radius*0.002,rel_tol=1e-11,abs_tol=1e-13)
                and struct.unpack_from("<d",streams[scalar.stream],scalar.offset)[0]==value,
                "circle diameter disagrees with native measurement")
        observations.append(dict(shape=["moProfileFeature_c","circle","diameter",parameter.name],
                                 source=sample["source"],checkpoint=sample["checkpoint"],owner=sketch.id,
                                 parameter=parameter.id,value=value,unit="m",stream=scalar.stream,offset=scalar.offset,
                                 operand_explicit=bool(operands),native_dimension=digest(dims[0])))
    Require(len({o["value"] for o in observations})>=2, "circle control lacks a diameter edit")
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
        record=json.loads(found[0])
        Require(digest(record)==baseline, "changed frozen registry")
        CheckFrozen(record)
        reader=Path(record["reader"]).resolve(strict=True)/"src"
        sys.path.insert(0,str(reader))
        import convert
        Require(Path(convert.__file__).resolve().is_relative_to(reader), "wrong retained reader")
        guard=Path(record["supervisor"]).parent/"Status.json"
        snapshot=ReadBytes(guard)
        Require(sha256(snapshot).hexdigest()==record["pins"][str(guard.resolve())], "native roster changed")
        groups,_,_=Candidates(json.loads(snapshot),None)
        rows=sorted((r for group in groups.values() for r in group if r[2]["case"]["recipe"]=="P02"),
                    key=lambda r:tuple(SourceKey(r)))
        seen=set(); selected=[]; checkpoint_index={}; skipped=0
        for row in rows:
            try:
                case=Preflight(db,row,observe=TimelineCase,checkpoint_index=checkpoint_index,training=exposure_tokens)
                Require(seen.isdisjoint(case["tokens"]), "overlapping circle evidence")
                seen.update(case["tokens"])
                selected.append(case)
                if len(selected)==2:break
            except (ValueError,TypeError,KeyError,OSError):
                skipped+=1
        Require(len(selected)==2, "insufficient circle training controls")
        training=[Observe(case,build) for case in selected]
        shapes={tuple(o["shape"]) for group in training for o in group["observations"]}
        Require(len(shapes)==1, "inconsistent training circle shape")
        candidate=dict(shape=list(next(iter(shapes))),field="diameter_m",unit="m",status="training_candidate",
                       training_streams=sorted({o["stream"] for group in training for o in group["observations"]}))
        frozen=digest(candidate)
        challenge_cases=[]
        for row in rows:
            if any(list(SourceKey(row))==case["source"] for case in selected):continue
            try:
                case=Preflight(db,row,observe=TimelineCase,checkpoint_index=checkpoint_index,training=exposure_tokens)
                Require(seen.isdisjoint(case["tokens"]), "overlapping circle evidence")
                seen.update(case["tokens"])
                challenge_cases.append(case)
                if len(challenge_cases)==2:break
            except (ValueError,TypeError,KeyError,OSError):
                skipped+=1
        Require(len(challenge_cases)==2 and digest(candidate)==frozen, "insufficient frozen circle challenge controls")
        challenge=[Observe(case,build) for case in challenge_cases]
        mismatches=[o for case in challenge for o in case["observations"] if o["shape"]!=candidate["shape"]]
        CheckFrozen(record)
        Require(ReadBytes(guard)==snapshot and db.execute("PRAGMA data_version").fetchone()==version,
                "circle training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,recipe="P02",candidate=candidate,
                    frozen_candidate=frozen,training=training,challenge=challenge,counterexamples=mismatches,
                    skipped=skipped,publication=False,qualification="independent unexposed validation required",
                    native_acceptance="not_established")
