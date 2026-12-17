# SPDX-License-Identifier: MIT
"""Compare working timeline owners to the exact native training checkpoint."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

from OperationFields import ReadBytes, Require
from Records import digest
from VerifyRules import CheckFrozen


def TrainingSources(inputs,groups,training):
    from ReplayRetained import SourceKey
    wanted={pin for pin in inputs if "archive:"+pin in training}
    found={pin:[] for pin in wanted}
    if not wanted:
        return found
    runs={}
    for group in groups.values():
        for row in group:
            run,identity,_,_=row
            key=list(SourceKey(row))
            if "source:"+digest(key) in training:
                runs.setdefault(run,{}).setdefault(identity,{})[tuple(key)]=row
    for run,cases in runs.items():
        for path in run.glob("NativeCheckpoints/*/*.json"):
            if "checkpoint:"+path.stem not in training:
                continue
            Require(path.resolve(strict=True)==path,"redirected native checkpoint")
            checkpoint=json.loads(ReadBytes(path))
            relevant=wanted.intersection(checkpoint["files"].values())
            if not relevant:
                continue
            Require(path.stem==digest(checkpoint) and checkpoint["exhausted"] is None
                    and len(checkpoint["outcomes"])==1,"invalid timeline checkpoint")
            key,outcome=next(iter(checkpoint["outcomes"].items()))
            Require(outcome is None,"failed timeline checkpoint")
            for row in cases.get("solidworks:"+key[:16],{}).values():
                for pin in relevant:
                    found[pin].append((row,path.stem))
    return found


def Compare(pin,binding,spec,record,rows,db,training):
    from SketchLengthTransfer import Preflight
    from SketchOnlyEvidence import TimelineCase
    Require(len(rows)==1,"no unique exclusively training-owned checkpoint")
    row,checkpoint=rows[0]
    case=Preflight(db,row,TimelineCase,training=training)
    sample,=[s for s in case["samples"] if s["source"]==pin and s["checkpoint"]==checkpoint]
    target=Path(binding["document"])
    data=ReadBytes(target)
    Require(sha256(data).hexdigest()==binding["document_sha256"],"working timeline changed")
    document=json.loads(data)
    Require(document["source"]["sha256"]==pin and binding["revision"]==spec["working_reader"]["revision"],
            "working timeline source or revision mismatch")
    path=Path(binding["path"])
    Require(ReadBytes(path)==sample["raw"],"working archive differs from native checkpoint")
    Require(sample["source"]==pin and sample["build"]==spec["build"],"checkpoint or build mismatch")
    from convert import open_document
    retained=open_document(sample["raw"],source_format="solidworks.sldprt",strict=True,
                           include_brep=False,include_tessellation=False)
    working=document["feature_timeline"]["$tuple"]
    measured=sample["native"]["feature_tree"]
    owners={step.id:step for step in retained.feature_timeline}
    Require(len(owners)==len(retained.feature_timeline),"duplicate retained owner")
    names=Counter(row["name"] for row in working)
    ids=Counter(row["id"] for row in working)
    native_names=Counter(row["name"] for row in measured)
    unique={f["name"]:f for f in measured if native_names[f["name"]]==1}
    matches={}
    held={}
    for row in working:
        key,name=row["id"],row["name"]
        attrs=row["attributes"]
        peer=owners.get(key)
        feature=unique.get(name)
        object_id=attrs.get("native_object_id")
        if (not name or names[name]!=1 or ids[key]!=1 or not feature or not feature["type"]
                or not peer or peer.name!=name or type(object_id)!=int or key!="sldprt:feature:"+str(object_id)
                or peer.attributes.get("native_object_id")!=object_id
                or peer.attributes.get("native_type")!=attrs.get("native_type")):
            held[key]="no unique cross-reader owner and native name"
            continue
        if any(feature[k] for k in ("suppressed","error_code","warning")):
            held[key]="native feature inactive or unhealthy"
            continue
        native=(row["definition"] or {}).get("object_data",{})
        cls=native.get("native_class")
        if not cls or native.get("native_object_id")!=object_id or getattr(peer.definition,"object_data",{}).get("native_class")!=cls:
            held[key]="no matching archive class"
            continue
        matches[key]=dict(name=name,object_id=object_id,archive_class=cls,
                          reader_type=attrs["native_type"],measured_type=feature["type"])
    CheckFrozen(record)
    Require(ReadBytes(path)==sample["raw"] and ReadBytes(target)==data,"working source changed")
    return dict(status="measured_subset" if matches else "held",source=pin,document=binding["document_sha256"],
                checkpoint=sample["checkpoint"],build=sample["build"],native=digest(sample["native"]),
                baseline=spec["baseline"],recipe=case["case"]["recipe"],training_case=case["source"],matches=matches,holds=held,
                unmatched_native=[f["name"] for f in measured if f["name"] not in {m["name"] for m in matches.values()}],
                registry_admission=False,native_acceptance="not_established")


def Align(inputs,spec,db,record,groups,training):
    if not inputs:
        return {}
    sys.path.insert(0,str(Path(record["reader"])/"src"))
    sources=TrainingSources(inputs,groups,training)
    results={}
    for pin,binding in inputs.items():
        try:
            results[pin]=Compare(pin,binding,spec,record,sources.get(pin,[]),db,training)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc:
            results[pin]=dict(status="held",reason=str(exc)[:240],registry_admission=False)
    return results
