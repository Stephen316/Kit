# SPDX-License-Identifier: MIT
"""Compare working timeline owners to the exact native training checkpoint."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

from MeasuredSource import FrozenSource
from OperationFields import ReadBytes, Require
from Records import digest
from VerifyRules import CheckFrozen


def Compare(pin, binding, spec, db):
    exposure={row[0] for row in db.execute("SELECT owner FROM exposure WHERE token=?",("archive:"+pin,))}
    Require(exposure=={"training"},"no exclusive training exposure for this archive")
    target=Path(binding["document"])
    data=ReadBytes(target)
    Require(sha256(data).hexdigest()==binding["document_sha256"],"working timeline changed")
    document=json.loads(data)
    Require(document["source"]["sha256"]==pin and binding["revision"]==spec["working_reader"]["revision"],
            "working timeline source or revision mismatch")
    path=Path(binding["path"])
    record,_,case,sample=FrozenSource(SimpleNamespace(source=path,baseline=spec["baseline"]),db)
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
                baseline=spec["baseline"],training_case=case["source"],matches=matches,holds=held,
                unmatched_native=[f["name"] for f in measured if f["name"] not in {m["name"] for m in matches.values()}],
                registry_admission=False,native_acceptance="not_established")


def Align(inputs,spec,db):
    results={}
    for pin,binding in inputs.items():
        try:
            results[pin]=Compare(pin,binding,spec,db)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc:
            results[pin]=dict(status="held",reason=str(exc)[:240],registry_admission=False)
    return results
