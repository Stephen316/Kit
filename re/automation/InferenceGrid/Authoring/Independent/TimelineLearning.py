# SPDX-License-Identifier: MIT
"""Learn structural archive-class labels on exposed saves and challenge on disjoint cases."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from SketchOnlyEvidence import TimelineCase
from OperationFields import ReadBytes, Require
from ReplayRetained import SourceKey
from Records import digest


def ObserveClasses(sample):
    from convert import open_document
    doc=open_document(sample["raw"],source_format="solidworks.sldprt",strict=True,
                      include_brep=False,include_tessellation=False)
    features=sample["native"]["feature_tree"]
    measured=Counter(f["name"] for f in features)
    owners=Counter(s.name for s in doc.feature_timeline)
    unique={f["name"]:f for f in features if measured[f["name"]]==1}
    observations=[]
    for step in doc.feature_timeline:
        obj=getattr(step.definition,"object_data",{})
        cls=obj.get("native_class")
        item=unique.get(step.name)
        owner=step.attributes.get("native_object_id")
        if (not cls or not item or not item["type"] or not step.name or owners[step.name]!=1
            or type(owner)!=int or obj.get("native_object_id")!=owner or step.id!="sldprt:feature:"+str(owner)
            or any(item[k] for k in ("suppressed","error_code","warning"))):
            continue
        observations.append(dict(owner=step.id,archive_class=cls,measured_type=item["type"]))
    return observations


def Fit(groups,training,build,db):
    from SketchLengthTransfer import Preflight
    checkpoints={}
    rows=defaultdict(list)
    for group in groups.values():
        for row in group:
            key=list(SourceKey(row))
            if "source:"+digest(key) in training:
                rows[row[2]["case"]["recipe"]].append((key,row))
    used=set()
    samples=[]
    held={}
    for recipe in sorted(rows):
        counts=Counter()
        count=0
        for key,row in sorted(rows[recipe],key=lambda pair:pair[0])[:8]:
            try:
                case=Preflight(db,row,TimelineCase,checkpoints,training=training)
                tokens=set(case["tokens"])
                Require(tokens<=training and used.isdisjoint(tokens),"unexposed or overlapping control")
                baseline,=[s for s in case["samples"] if s["file"].lower().endswith("-baseline-a.sldprt")]
                Require(baseline["build"]==build,"control build changed")
                observations=ObserveClasses(baseline)
                Require(observations,"no aligned archive classes")
                for item in observations:
                    item["role"]="challenge" if counts[item["archive_class"]]>=2 else "fit"
                counts.update({item["archive_class"] for item in observations})
                samples.append(dict(recipe=recipe,
                    source=baseline["source"],checkpoint=baseline["checkpoint"],native=digest(baseline["native"]),
                    evidence=key,observations=observations))
                used.update(tokens)
                held.pop(recipe,None)
                count+=1
                if min(counts.values())>=4:
                    break
            except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
                if not count:
                    held[recipe]=str(exc)[:180]
    labels=defaultdict(lambda:defaultdict(set))
    tests=defaultdict(list)
    for sample in samples:
        for item in sample["observations"]:
            cls=item["archive_class"]
            if item["role"]=="fit":
                labels[cls][item["measured_type"]].add(sample["source"])
            else:
                tests[cls].append((sample["source"],item["measured_type"]))
    rules={}
    unresolved={}
    for cls in sorted(set(labels)|set(tests)):
        options=labels[cls]
        if len(options)!=1 or len(next(iter(options.values())))<2:
            unresolved[cls]="ambiguous or insufficient fit controls"
            continue
        value=next(iter(options))
        if len({r for r,_ in tests[cls]})<2 or any(v!=value for _,v in tests[cls]):
            unresolved[cls]="insufficient or conflicting challenge controls"
            continue
        rules[cls]=dict(native_type=value,fit=sorted(options[value]),challenge=sorted({r for r,_ in tests[cls]}))
    return dict(build=build,rules=rules,unresolved=unresolved,samples=samples,holds=held,
                exposure="training",registry_admission=False,native_acceptance="not_established"),used

def Transfer(pin,binding,spec,model,model_pin,used,measured):
    from convert.adapters.solidworks import SldprtArchive
    data=ReadBytes(Path(binding["document"]))
    raw=ReadBytes(Path(binding["path"]))
    document=json.loads(data)
    Require(sha256(data).hexdigest()==binding["document_sha256"] and
            sha256(raw).hexdigest()==document["source"]["sha256"]==pin and
            binding["revision"]==spec["working_reader"]["revision"],"working timeline evidence changed")
    stream=SldprtArchive.from_bytes(raw).streams["Contents/Config-0-ResolvedFeatures"]
    replay=("archive:"+pin in used or "resolved:"+sha256(stream).hexdigest() in used)
    rows=document["feature_timeline"]["$tuple"]
    ids=Counter(row["id"] for row in rows)
    candidates={}
    holds={}
    for row in rows:
        key=row["id"]
        obj=(row["definition"] or {}).get("object_data",{})
        cls=obj.get("native_class")
        owner=row["attributes"].get("native_object_id")
        if not cls or cls not in model["rules"]:
            holds[key]=model["unresolved"].get(cls,"missing or unlearned archive class")
            continue
        if (type(owner)!=int or key!="sldprt:feature:"+str(owner) or ids[key]!=1
                or obj.get("native_object_id")!=owner or obj.get("native_stream")!="Contents/Config-0-ResolvedFeatures"):
            holds[key]="archive object ownership unresolved"
            continue
        value=model["rules"][cls]["native_type"]
        observed=measured.get("matches",{}).get(key)
        if observed and (observed["archive_class"]!=cls or observed["measured_type"]!=value):
            holds[key]="counterexample to structural type mapping"
            continue
        candidates[key]=dict(archive_class=cls,native_type=value,measured=bool(observed))
    return dict(status="candidate" if candidates else "held",source=pin,document=binding["document_sha256"],
                model_sha256=model_pin,archive_or_stream_replay=replay,candidates=candidates,holds=holds,
                build=measured.get("build"),registry_admission=False,native_acceptance="not_established")


def Learn(inputs,spec,record,groups,training,timelines,db):
    if not inputs:
        return {}
    sys.path.insert(0,str(Path(record["reader"])/"src"))
    model,used=Fit(groups,training,spec["build"],db)
    model.update(reader_revision=record["reader_revision"],baseline=spec["baseline"],
                 working_reader=spec["working_reader"]["revision"])
    pin=digest(model)
    results={}
    for source,binding in inputs.items():
        try:
            results[source]=Transfer(source,binding,spec,model,pin,used,timelines.get(source,{}))
        except (ValueError,TypeError,KeyError,OSError,RuntimeError) as exc:
            results[source]=dict(status="held",reason=str(exc)[:240])
    return dict(model=model,model_sha256=pin,results=results)
