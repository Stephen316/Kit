# SPDX-License-Identifier: MIT
"""Reapply a validated retained radius to a separate research document."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def Comparison(inference,pin):
    rows=inference.get("working",{}).get(pin,[])
    if len(rows)!=1 or rows[0].get("status")!="native_field_match":
        return None
    row=rows[0]
    plan=inference["candidate"]["plan"]
    if (row.get("build")!=plan["build"] or not row.get("build") or row.get("missing_mirrors")!=[]
            or row["rule"]!=inference["rule"] or not row.get("capture_revision")):
        return None
    return dict(fields={"radius_m":row["radius"]},owner=row["owner"],native=sha256(json.dumps(row["native"],sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest(),
                checkpoint=row["report"],build=row["build"],revision=row["capture_revision"],
                exposure="native_comparison")


def VerifyRetry(pin,result,candidate,proof,working,owner):
    from OperationFields import Require,digest
    if result["exposure"]=="retained_replay":
        return
    receipts=proof["receipts"]
    Require(digest(proof)==result["proof"] and candidate==proof["candidate"]
            and len(receipts)==2 and len({r["report"] for r in receipts})==2
            and all(r["matches"] for r in receipts),"radius publication differs")
    matches=[(r["report"],m) for r in receipts for m in r["matches"] if m["source"]==pin]
    if result["exposure"]=="validation_replay":
        (report,match),=matches
        Require(report==result["native"] and match["owner"]==owner and match["fields"]==result["fields"]
                and match["checkpoint"]==result["checkpoint"],"radius validation binding changed")
    else:
        from ProgressCapture import Read
        row,=working
        report=Read(Path(row["comparison_path"]),row["report"])
        Require(report["measurements"]["exact_application_build"]==row["build"] and
                row["native"]["radius_m"]==row["radius"]["value"] and
                any(sha256(Path(item["path"]).read_bytes()).hexdigest()==pin for item in report["archives"]),
                "working comparison source changed")
        expected=Comparison(dict(candidate=candidate,working={pin:working},rule=result["rule"]),pin)
        Require(not matches and expected and result==dict(expected,proof=result["proof"],rule=result["rule"])
                and result["owner"]==owner,"radius comparison binding changed")


def Publish(folder, entry, inference, reader):
    if not entry["strict"] or inference["status"]!="qualified_field":
        raise ValueError("unqualified radius model")
    pin=entry["sha256"]
    retry=inference["retries"].get(pin) or Comparison(inference,pin)
    if not retry or entry["radius"]!=dict(rule=inference["rule"],proof=inference["publication"],**retry):
        raise ValueError("radius evidence changed")
    payload=dict(source=entry["source"], pin=entry["sha256"], document=entry["document"],
                 revision=entry["revision"], strict=entry["strict"], radius=entry["radius"],
                 candidate=inference["candidate"], proof=inference.get("publication_path"),
                 working=inference.get("working",{}).get(pin,[]), status=inference["status"], reader=reader)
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
    Require(request["status"]=="qualified_field" and result["exposure"] in ("retained_replay","validation_replay","native_comparison") and
            result["proof"] and result["native"] and result["checkpoint"] and
            digest(candidate)==result["rule"] and plan["recipe"]=="fillet-constant",
            "unverified radius retry")
    step,=[s for s in doc.feature_timeline if s.attributes.get("native_type")=="Fillet"]
    from ProgressCapture import Read
    proof=Read(Path(request["proof"])) if result["exposure"]!="retained_replay" else None
    VerifyRetry(request["pin"],result,candidate,proof,request["working"],step.id)
    param,=[p for p in doc.parameters if p.owner_id==step.id and p.name==plan["bindings"]["radius_m"]]
    Require(param.id in step.parameter_ids and param.expression is None and param.value.unit=="mm" and
            param.value==step.definition.radius and not step.definition.variable_radius_parameter_ids and
            param.value.value==step.attributes["radius_mm"],"ambiguous fillet dimension")
    row=OwnerInputs(raw,doc,step,True)
    field=row["values"][param.name]
    Require(row["signature"] in plan["signatures"] and field==result["fields"]["radius_m"] and
            set(candidate["mirror_deltas"])<=set(field["mirror_deltas"]) and field["unit"]=="m",
            "typed radius differs from qualified retry")
    observed=step.attributes.get("solidworks.research_fillet_radius")
    if observed is not None:
        from FilletRadiusOwner import Extract
        owned=Extract(raw,step.attributes["native_object_id"])
        Require(observed["source"]==request["pin"] and observed["status"]=="provisional_radius"
                and owned["owner_name"]==step.name and owned["radius"]["parameter_name"]==param.name
                and owned["radius"]["metres"]==field["value"]==observed["fields"]["radius"]["metres"]
                and owned["radius"]["provenance"]["offset"]==observed["fields"]["radius"]["provenance"]["offset"],
                "learned radius differs from the native parameter owner")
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
                displayed_mm=observed["displayed_mm"] if observed else param.value.value,radius_mm=value.value,native_acceptance="not_established")


if __name__=="__main__":
    print(json.dumps(Build(Path(sys.argv[1]),json.load(sys.stdin))))
