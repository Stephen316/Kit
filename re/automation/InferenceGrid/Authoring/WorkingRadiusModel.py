# SPDX-License-Identifier: MIT
"""Reapply a validated retained radius to a separate research document."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def Publish(folder, entry, inference, reader):
    if not entry["strict"] or inference["status"]!="qualified_field":
        raise ValueError("unqualified radius model")
    retry=inference["retries"][entry["sha256"]]
    if entry["radius"]!=dict(rule=inference["rule"],proof=inference["publication"],**retry):
        raise ValueError("radius evidence changed")
    payload=dict(source=entry["source"], pin=entry["sha256"], document=entry["document"],
                 revision=entry["revision"], strict=entry["strict"], radius=entry["radius"],
                 candidate=inference["candidate"], status=inference["status"], reader=reader)
    proc=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),str(folder)],
                        input=json.dumps(payload).encode(),capture_output=True,timeout=120)
    if proc.returncode:
        raise ValueError(proc.stderr.decode(errors="replace")[-400:])
    return json.loads(proc.stdout)


def Build(folder, request):
    here=Path(__file__).resolve().parent
    sdk=Path(request["reader"]["root"]).resolve(strict=True)
    sys.path[:0]=[str(sdk/"src"),str(here/"Independent"),str(here),str(here.parents[1])]
    from ProgressCapture import Worktree
    from OperationFields import OwnerInputs, Require, digest
    from interchange.document.Models.DocumentModel import CadDocument
    from interchange.Core.Common import FreezeMapping
    revision=request["revision"]
    Require(revision==request["reader"]["revision"] and request["strict"] is True,"strict reader required")
    Worktree(sdk,revision)
    source=Path(request["source"])
    original=folder/"document.json"
    raw=source.read_bytes()
    encoded=original.read_bytes()
    doc=CadDocument.from_json(encoded.decode("utf-8"))
    Require(sha256(raw).hexdigest()==doc.source.sha256==request["pin"] and
            sha256(encoded).hexdigest()==request["document"] and doc.source.path==str(source),
            "source or document changed")
    result=request["radius"]
    candidate=request["candidate"]
    plan=candidate["plan"]
    Require(request["status"]=="qualified_field" and result["exposure"]=="retained_replay" and
            result["proof"] and result["native"] and result["checkpoint"] and
            digest(candidate)==result["rule"] and plan["recipe"]=="fillet-constant",
            "unverified radius retry")
    step,=[s for s in doc.feature_timeline if s.attributes.get("native_type")=="Fillet"]
    param,=[p for p in doc.parameters if p.owner_id==step.id and p.name==plan["bindings"]["radius_m"]]
    Require(param.id in step.parameter_ids and param.expression is None and param.value.unit=="mm" and
            param.value==step.definition.radius and not step.definition.variable_radius_parameter_ids and
            param.value.value==step.attributes["radius_mm"],"ambiguous fillet dimension")
    row=OwnerInputs(raw,doc,step,True)
    field=row["values"][param.name]
    Require(row["signature"] in plan["signatures"] and field==result["fields"]["radius_m"] and
            set(candidate["mirror_deltas"])<=set(field["mirror_deltas"]) and field["unit"]=="m",
            "typed radius differs from qualified retry")
    value=replace(param.value,value=field["value"]*1000)
    changed=replace(param,value=value,attributes=FreezeMapping(dict(param.attributes,
        native_value=field["value"],research_radius_rule=result["rule"])))
    feature=replace(step,definition=replace(step.definition,radius=value),
                    attributes=FreezeMapping(dict(step.attributes,radius_mm=value.value)))
    provenance=dict(input_document=request["document"],parameter=param.id,**result)
    updated=replace(doc,parameters=tuple(changed if p is param else p for p in doc.parameters),
                    feature_timeline=tuple(feature if s is step else s for s in doc.feature_timeline),
                    metadata=FreezeMapping({**doc.metadata,"solidworks.research_radius":provenance}))
    data=updated.to_json(indent=None).encode("utf-8")
    restored=CadDocument.from_json(data.decode("utf-8"))
    Require(restored.to_json(indent=None)==updated.to_json(indent=None),"radius document round trip failed")
    Worktree(sdk,revision)
    Require(original.read_bytes()==encoded and source.read_bytes()==raw,"radius input changed during publication")
    target=folder/"RadiusModel.json"
    temp=target.with_suffix(".tmp")
    temp.write_bytes(data)
    temp.replace(target)
    return dict(artifact=target.name,sha256=sha256(data).hexdigest(),parameter=param.id,
                displayed_mm=param.value.value,radius_mm=value.value,native_acceptance="not_established")


if __name__=="__main__":
    print(json.dumps(Build(Path(sys.argv[1]),json.load(sys.stdin))))
