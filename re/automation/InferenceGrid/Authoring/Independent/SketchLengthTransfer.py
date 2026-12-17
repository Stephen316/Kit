# SPDX-License-Identifier: MIT
"""Fit and challenge typed sketch length bindings using training-owned cases."""
import json
import math
import sqlite3
import struct
import sys
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from CaseEvidence import CaseEvidence, ControlTokens
from OperationFields import ReadBytes, Require
from ReplayRetained import Candidates, Object, ReadBundle, Result, SourceKey
from Records import digest
from VerifyRules import CheckFrozen


def TrainingOnly(db, tokens):
    return all({r[0] for r in db.execute("SELECT DISTINCT owner FROM exposure WHERE token=?",(token,))} == {"training"}
               for token in tokens)


def Preflight(db, row, observe=CaseEvidence, checkpoint_index=None, *, training=None):
    def exclusive(tokens):
        return TrainingOnly(db,tokens) if training is None else tokens<=training
    from convert.adapters.solidworks import SldprtArchive
    run,identity,sample,history=row
    result=Result(run/"Store",history["jobs"][0],"capture.catalogue.solidworks.batch")
    proof=result["result"]["records"]["cases"][identity]
    key=digest(proof["case"])
    Require(proof["native_verified"] is True and proof["verification_mode"]=="fresh_process"
            and identity=="solidworks:"+key[:16] and sample["case"]==dict(proof["case"],id=key[:16]),
            "wrong retained control")
    tokens=set(ControlTokens(sample["case"])) | {"source:"+digest(list(SourceKey(row)))}
    tokens.update("archive:"+item["sha256"] for item in proof["archives"].values())
    Require(exclusive(tokens), "control contains non-training or unrecorded evidence")
    if checkpoint_index is None:
        checkpoint_index={}
    if run not in checkpoint_index:
        index={}
        for path in run.glob("NativeCheckpoints/*/*.json"):
            checkpoint=json.loads(ReadBytes(path))
            if len(checkpoint["outcomes"])!=1 or checkpoint["exhausted"] is not None:
                continue
            identity,outcome=next(iter(checkpoint["outcomes"].items()))
            if outcome is None:
                Require(path.stem==digest(checkpoint), "checkpoint changed")
                index.setdefault(identity,[]).append(path.stem)
        checkpoint_index[run]=index
    checkpoints=checkpoint_index[run].get(key,[])
    Require(len(checkpoints)==1 and exclusive({"checkpoint:"+checkpoints[0]}), "checkpoint not exclusively training")
    tokens.add("checkpoint:"+checkpoints[0])
    role=proof["bundle_artifact"]
    data=Object(run/"Store",result["output_artifacts"][role]["sha256"],256*1024*1024)
    sources=ReadBundle(data,proof["archives"])
    for raw in sources.values():
        stream=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
        resolved="resolved:"+sha256(stream).hexdigest()
        Require(exclusive({resolved}), "resolved stream not exclusively training")
        tokens.add(resolved)
    case=observe(row)
    Require(set(case["tokens"])==tokens and exclusive(tokens), "control exposure changed during preflight")
    return case


def Observe(case, build):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    observations=[]
    rejected={"reference":0,"ambiguous":0}
    for sample in case["samples"]:
        Require(sample["build"]==build, "different control build")
        raw=sample["raw"]
        doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
        streams=SldprtArchive.from_bytes(raw).streams
        parameters={p.id:p for p in doc.parameters}
        Require(len(parameters)==len(doc.parameters), "duplicate decoded parameter identity")
        for sketch in doc.sketches:
            features=[f for f in sample["native"]["feature_tree"] if f["name"]==sketch.name and f["type"]=="ProfileFeature"]
            if len(features)!=1 or sum(s.name==sketch.name for s in doc.sketches)!=1:
                rejected["ambiguous"]+=1
                continue
            feature=features[0]
            Require(not any(feature[k] for k in ("suppressed","error_code","warning")), "invalid native sketch")
            for parameter_id in sketch.parameter_ids:
                parameter=parameters[parameter_id]
                native=[d for d in feature["dimensions"] if d["name"]==parameter.name]
                if len(native)!=1:
                    rejected["ambiguous"]+=1
                    continue
                if native[0]["driven_state"]!=2:
                    rejected["reference"]+=1
                    continue
                attrs=parameter.attributes
                if attrs.get("native_unit")!="m" or attrs.get("native_role") not in ("native","unresolved"):
                    continue
                state=attrs["native_role"]
                if state=="native":
                    spans=[s for s in (parameter.provenance.spans if parameter.provenance else ())
                           if s.record_kind=="dimension-scalar" and s.length==8]
                    if len(spans)!=1:
                        rejected["ambiguous"]+=1
                        continue
                    value,stream,offset=attrs.get("native_value"),spans[0].stream,spans[0].offset
                else:
                    spans=[s for s in (sketch.provenance.spans if sketch.provenance else ())
                           if s.record_kind=="sketch-record" and s.stream=="Contents/Config-0-ResolvedFeatures"]
                    if len(spans)!=1 or spans[0].stream not in streams:
                        rejected["ambiguous"]+=1
                        continue
                    span=spans[0];data=streams[span.stream]
                    Require(0<=span.offset<span.offset+span.length<=len(data), "invalid sketch span")
                    scalars=[v for v in ParseScalars(data,ParseNames(data)) if v.name==parameter.name
                             and v.role=="native" and v.object_id is not None
                             and span.offset<v.name_offset<v.value_offset<=span.offset+span.length-8]
                    if len(scalars)!=1:
                        rejected["ambiguous"]+=1
                        continue
                    value,stream,offset=scalars[0].value,span.stream,scalars[0].value_offset
                expected=native[0]["system_value"]
                Require(type(value) in (int,float) and type(expected) in (int,float) and math.isfinite(value)
                        and math.isfinite(expected) and math.isclose(value,expected,rel_tol=1e-11,abs_tol=1e-13),
                        "native sketch scalar mismatch")
                Require(stream in streams and 0<=offset<=len(streams[stream])-8
                        and struct.unpack_from("<d",streams[stream],offset)[0]==value, "sketch scalar bytes changed")
                observations.append(dict(shape=["ProfileFeature","length",parameter.name],stream=stream,source=sample["source"],
                                         checkpoint=sample["checkpoint"],owner=sketch.id,parameter=parameter.id,
                                         value=value,offset=offset,reader_state=state))
    unique={}
    for observation in observations:
        key=(observation["source"],tuple(observation["shape"]))
        unique.setdefault(key,[]).append(observation)
    clean=[]
    for group in unique.values():
        if len(group)!=1:
            rejected["ambiguous"]+=len(group)
        else:
            clean.append(group[0])
    return dict(source=case["source"],tokens=case["tokens"],observations=clean,rejected=rejected)


def Learn(store_path, baseline, build):
    store=Path(store_path).absolute()
    Require(store.resolve(strict=True)==store, "redirected exposure store")
    with closing(sqlite3.connect(store.as_uri()+"?mode=ro",uri=True,isolation_level=None)) as db:
        version=db.execute("PRAGMA data_version").fetchone()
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
        raw=ReadBytes(guard)
        Require(sha256(raw).hexdigest()==record["pins"][str(guard.resolve())], "native roster changed")
        groups,_,_=Candidates(json.loads(raw),None)
        exposure_tokens=frozenset(r[0] for r in db.execute(
            "select token from exposure group by token having min(owner)='training' and max(owner)='training'"))
        checkpoints={}
        seen=set();cohorts={};held={}
        for recipe in ("P03","P04"):
            selected=[];held[recipe]=0
            rows=sorted((r for group in groups.values() for r in group if r[2]["case"]["recipe"]==recipe),
                        key=lambda r:tuple(SourceKey(r)))
            for row in rows:
                try:
                    case=Preflight(db,row,checkpoint_index=checkpoints,training=exposure_tokens)
                    Require(seen.isdisjoint(case["tokens"]), "overlapping retained evidence")
                    seen.update(case["tokens"])
                    selected.append(case)
                    if len(selected)==2:break
                except (ValueError,TypeError,KeyError,OSError) as exc:
                    held[recipe]+=1
            Require(len(selected)==2, "insufficient disjoint training controls for "+recipe)
            if recipe=="P03":
                training=[Observe(case,build) for case in selected]
                shared=set(tuple(o["shape"]) for o in training[0]["observations"])
                shared.intersection_update(tuple(o["shape"]) for o in training[1]["observations"])
                models=[]
                for shape in sorted(shared):
                    values={o["value"] for group in training for o in group["observations"] if tuple(o["shape"])==shape}
                    if len(values)>=2:
                        models.append(dict(shape=list(shape),field="length",unit="m",
                                           training_streams=sorted({o["stream"] for group in training for o in group["observations"] if tuple(o["shape"])==shape}),
                                           status="training_candidate"))
                Require(models, "no varied typed sketch training bindings")
                frozen=digest(models)
                cohorts[recipe]=training
            else:
                Require(digest(models)==frozen, "training candidates changed before challenge")
                challenge=[Observe(case,build) for case in selected]
                cohorts[recipe]=challenge
        transfer=[]
        counterexamples=[]
        for model in models:
            per_case=[[o for o in case["observations"] if o["shape"]==model["shape"]] for case in cohorts["P04"]]
            if all(per_case):
                transfer.append(dict(model=model,observations=per_case,status="training_recipe_transfer"))
            else:
                counterexamples.append(dict(model=model,missing_cases=[i for i,items in enumerate(per_case) if not items]))
        CheckFrozen(record)
        Require(ReadBytes(guard)==raw and db.execute("PRAGMA data_version").fetchone()==version,
                "training roster changed")
        return dict(status="training_only",build=build,baseline=baseline,training_recipe="P03",challenge_recipe="P04",
                    frozen_candidates=frozen,models=models,transfer=transfer,counterexamples=counterexamples,cohorts=cohorts,held=held,
                    qualification="independent unexposed validation required",
                    publication=False,native_acceptance="not_established")
