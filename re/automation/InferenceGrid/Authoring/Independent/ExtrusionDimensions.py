# SPDX-License-Identifier: MIT
"""Learn owner-local extrusion bindings without inferring identity from equal lengths."""
import math
from hashlib import sha256
from pathlib import Path


def Dimensions(raw, owner):
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Native import ParseNames, ParseScalars
    span, = [s for s in owner.provenance.spans if s.record_kind in ("feature-record","typed-archive-object")
             and s.stream == "Contents/Config-0-ResolvedFeatures"]
    data = SldprtArchive.from_bytes(raw).streams[span.stream]
    end = span.offset + span.length
    if not 0 <= span.offset < end <= len(data):
        raise ValueError("invalid owner span")
    result = {}
    for scalar in ParseScalars(data, ParseNames(data)):
        if not span.offset < scalar.name_offset < end:
            continue
        if (scalar.role != "native" or scalar.object_id is None or scalar.name in result
                or not scalar.name_offset < scalar.value_offset <= end-8 or not math.isfinite(scalar.value)):
            raise ValueError("ambiguous extrusion scalar")
        result[scalar.name] = dict(value=scalar.value, offset=scalar.value_offset)
    return result


def Shape(signature, dimensions):
    return [signature[key] for key in ("family_code","operation_code","termination_code")] + [sorted(dimensions)]


def Fit(training):
    models = []
    for recipe, rows in training.items():
        shapes = [Shape(r["signature"],r["dimensions"]) for r in rows]
        if not shapes or any(s != shapes[0] for s in shapes) or not shapes[0][-1]:
            continue
        fields = {}
        for key in sorted(rows[0]["operation"]):
            if not key.endswith("_m"):
                continue
            values = [r["operation"].get(key) for r in rows]
            if any(type(v) not in (int,float) or not math.isfinite(v) for v in values) or len(set(values)) < 2:
                continue
            names = [name for name in shapes[0][-1] if all(
                r["dimensions"][name]["value"] == v for r,v in zip(rows,values,strict=True))]
            if len(names)==1:
                fields[key]=names[0]
        if fields and len(set(fields.values())) == len(fields):
            models.append(dict(recipe=recipe, shape=shapes[0], fields=fields))
    return models


def Challenge(models, tests):
    for model in models:
        checked = []
        failures = []
        for recipe, rows in tests.items():
            for r in rows:
                match = Shape(r["signature"],r["dimensions"]) == model["shape"]
                if match != (recipe == model["recipe"]) or (match and any(
                        r["dimensions"][name]["value"] != r["operation"].get(key)
                        for key,name in model["fields"].items())):
                    failures.append(r["source"])
                elif match:
                    checked.append(r["source"])
        model.update(matches=checked,counterexamples=failures,status="held")
        if checked and not failures and len(tests)>=3 and all(tests.values()):
            model["status"]="retained_candidate"


def Shared(models, training, tests):
    shared=[]
    for prefix in sorted({tuple(m["shape"][:3]) for m in models}):
        rows=[r for group in (training,tests) for batch in group.values() for r in batch
              if Shape(r["signature"],r["dimensions"])[:3]==list(prefix)]
        peers=[m for m in models if m["shape"][:3]==list(prefix)]
        if len(peers)<3 or any(m["status"]!="retained_candidate" for m in peers):
            continue
        common=set.intersection(*(set(m["fields"].items()) for m in peers))
        fields={k:n for k,n in sorted(common) if all(
            n in r["dimensions"] and r["dimensions"][n]["value"]==r["operation"].get(k)
            for r in rows)}
        if fields:
            shared.append(dict(prefix=list(prefix),fields=fields,recipes=[m["recipe"] for m in peers],
                               observations=len(rows),schemas=sorted({r["signature"]["schema_code"] for r in rows})))
    return shared


def Project(path, pin, models, shared):
    from convert import open_document
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("working extrusion source changed")
    doc=open_document(raw,source_format="solidworks.sldprt",strict=True,include_brep=False,include_tessellation=False)
    results=[]
    for owner in doc.feature_timeline:
        attrs=owner.attributes
        if attrs.get("native_type")!="Extrusion":
            continue
        result=dict(owner=owner.id,status="held",native_acceptance="not_established")
        results.append(result)
        try:
            dims=Dimensions(raw,owner)
            shape=result["shape"]=Shape(attrs,dims)
            matches=[m for m in models if m["shape"]==shape and m["status"]=="retained_candidate"]
            if len(matches)!=1:
                result["reason"]="no unique challenged dimension mapping"
                for rule in shared:
                    if (shape[:3]==rule["prefix"] and attrs.get("schema_code") in rule["schemas"]
                            and all(n in dims for n in rule["fields"].values())):
                        result.update(shared_candidates={k:dims[n] for k,n in rule["fields"].items()},
                                      reason="unseen dimension set requires independent controls")
                continue
            model,=matches
            result.update(candidate=model["recipe"],fields={key:dims[name] for key,name in model["fields"].items()},
                          reason="build and independent qualification required")
        except (ValueError,KeyError,TypeError) as exc:
            result["reason"]=str(exc)[:180]
    return results


def ChallengeWorking(models,targets,timelines,inputs,spec):
    """Use only the training-owned native checkpoint for the same working bytes."""
    failures={}
    for pin,rows in targets.items():
        timeline=timelines.get(pin,{})
        if (timeline.get("status")!="measured_subset" or timeline.get("source")!=pin
                or timeline.get("baseline")!=spec["baseline"] or timeline.get("build")!=spec["build"]
                or timeline["document"]!=inputs[pin]["document_sha256"]):
            continue
        for row in rows:
            recipe=row.get("candidate")
            if not recipe or timeline["recipe"]!=recipe:
                continue
            check=timeline["typed_checks"].get(row["owner"],{})
            if check.get("status")!="training_replay_match" or check["publication"] is not False:
                continue
            native=check["fields"].get("native_metres",{})
            if not row["fields"] or not set(row["fields"])<=native.keys():
                continue
            mismatch=sorted(key for key,field in row["fields"].items() if field["value"]!=native[key])
            proof={k:timeline[k] for k in ("source","document","baseline","build","checkpoint","native","training_case")}
            row["training_comparison"]=dict(proof,owner=row["owner"],native_metres=native,
                status="counterexample" if mismatch else "training_replay_match",differences=mismatch,
                registry_admission=False,publication=False)
            row["reason"]="independent qualification required"
            if mismatch:
                failures.setdefault(recipe,set()).add(pin)
    for model in models:
        if model["recipe"] in failures:
            model.update(status="held",working_counterexamples=sorted(failures[model["recipe"]]))
    return failures
