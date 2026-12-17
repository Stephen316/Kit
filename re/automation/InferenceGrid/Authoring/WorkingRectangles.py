# SPDX-License-Identifier: MIT
"""Bind a provisional feature sketch to the exact serialized reader graph."""
from hashlib import sha256
import json
from pathlib import Path


def Check(condition, reason):
    if not condition:
        raise ValueError(reason)


def Bind(entry, folder, transfer):
    pin=entry["sha256"]
    target=transfer.get("targets",{}).get(pin)
    if not target:
        return None
    if target.get("status")!="provisional":
        return dict(status="held",reason=target.get("reason","no matching rectangle"),holds=target.get("holds",[]))
    try:
        payload=(folder/"document.json").read_bytes()
        doc=json.loads(payload)
        Check(entry["strict"] and sha256(payload).hexdigest()==entry["document"] and
              doc["source"]["sha256"]==target["source"]==pin and
              sha256(Path(entry["source"]).read_bytes()).hexdigest()==pin,"working sketch inputs changed")
        Check(target["publication"] is False and target["native_acceptance"]=="not_established" and
              target["build_basis"]=="source_attestation" and target["build_evidence"] and
              all(e["source"]==pin and e["build"]==target["build"] and e["checkpoint"] and e["native"]
                  for e in target["build_evidence"]) and
              target["program_sha256"]==transfer["program"]["sha256"],"unbound rectangle evidence")
        sketches=doc["sketches"]["$tuple"]
        parameters=doc["parameters"]["$tuple"]
        owners=target["owners"]
        Check(owners and len({s["owner"] for s in owners})==len(owners),"duplicate rectangle owner")
        for owner in owners:
            sketch,=[s for s in sketches if s["id"]==owner["owner"]]
            Check(sketch["support_plane_id"]==owner["support"] and
                  [e["id"] for e in sketch["entities"]["$tuple"]]==[e["id"] for e in owner["entities"]] and
                  sketch["parameter_ids"]["$tuple"]==[f["parameter"] for f in owner["fields"]],
                  "rectangle support or sketch roster changed")
            for field in owner["fields"]:
                parameter,=[p for p in parameters if p["id"]==field["parameter"]]
                Check(parameter["name"]==field["name"] and
                      parameter["attributes"].get("equation_source")==field["equation"],
                      "rectangle parameter identity or equation changed")
            for c, measured in zip(sketch["constraints"]["$tuple"],owner["constraints"],strict=True):
                refs=[dict(entity=r["entity_id"],point=r["point"]) for r in c["references"]["$tuple"]]
                Check(refs==measured["references"] and c["parameter_id"]==measured["parameter"] and
                      all(c[k]==measured[k] for k in ("id","kind","driving","suppressed")),
                      "rectangle constraint identity changed")
        return dict(target,document=entry["document"])
    except (ValueError,TypeError,KeyError,OSError) as exc:
        return dict(status="held",reason=str(exc)[:240])


def BindRadial(entry,folder,transfer):
    pin=entry["sha256"]
    result=transfer.get("targets",{}).get(pin)
    if not result or result.get("status")!="provisional":
        return dict(status="held",reason=(result or transfer).get("reason","missing revolve profile evidence"))
    try:
        doc=BoundDocument(entry,folder,transfer,result)
        fields=result["fields"]
        step,=[s for s in doc["feature_timeline"]["$tuple"] if s["attributes"].get("native_type")=="Revolve"]
        sketch,=[s for s in doc["sketches"]["$tuple"] if s["id"]==fields["owner"]]
        Check(step["id"]==fields["feature"] and entry["revolve_owners"]==[step["id"]] and
              sketch["support_plane_id"]==fields["support"] and
              [e["id"] for e in sketch["entities"]["$tuple"] if not e["construction"] and e["kind"]["value"]=="line"]==
              [e["id"] for e in fields["entities"]],"revolve profile ownership differs")
        Check(step["sketch_id"]==sketch["id"],"revolve sketch reference changed")
        line=result["detail"].get("construction")
        if line:
            construction,=[e for e in sketch["entities"]["$tuple"] if e["construction"] and e["kind"]["value"]=="line"]
            Check(line["id"]==construction["id"],"construction line identity changed")
        dimensions=result["detail"]["dimensions"]
        Check(result["dimensions_status"]=="provisional" and len(dimensions)==3 and
              {field["parameter"] for field in dimensions}==set(sketch["parameter_ids"]["$tuple"]),
              "revolve dimension roster differs")
        for field in dimensions:
            param,=[p for p in doc["parameters"]["$tuple"] if p["id"]==field["parameter"]]
            Check(param["name"]==field["name"] and field["driving"] is True and
                  param["role"]["value"]=="driving","revolve driving dimension changed")
        return dict(result,document=entry["document"])
    except (TypeError,KeyError,ValueError,OSError) as exc:
        return dict(status="held",reason=str(exc)[:240])


def BoundDocument(entry,folder,transfer,result):
    pin=entry["sha256"]
    raw=(folder/"document.json").read_bytes()
    doc=json.loads(raw)
    Check(entry["strict"] and sha256(raw).hexdigest()==entry["document"] and
          doc["source"]["sha256"]==result["source"]==pin and
          sha256(Path(entry["source"]).read_bytes()).hexdigest()==pin,"sketch inputs changed")
    Check(result["publication"] is False and result["native_acceptance"]=="not_established" and
          result["build_basis"]=="source_attestation" and result["build_evidence"] and
          all(e["source"]==pin and e["build"]==result["build"] and e["checkpoint"] and e["native"]
              for e in result["build_evidence"]) and
          result["program_sha256"]==transfer["program"]["sha256"],"unbound sketch evidence")
    return doc


def BindHole(entry,folder,transfer):
    result=transfer.get("targets",{}).get(entry["sha256"])
    if not result or result.get("status")!="provisional":
        return dict(status="held",reason=(result or transfer).get("reason","missing local hole evidence"))
    try:
        doc=BoundDocument(entry,folder,transfer,result)
        fields=result["fields"]
        step,=[s for s in doc["feature_timeline"]["$tuple"] if s["id"]==fields["feature"]]
        Check(entry["hole_owners"]==[step["id"]] and step["sketch_id"]==fields["owner"] and
              step["attributes"]["native_type"]=="Cut" and not step["suppressed"],"hole owner changed")
        sketch,=[s for s in doc["sketches"]["$tuple"] if s["id"]==step["sketch_id"]]
        circle,=[e for e in sketch["entities"]["$tuple"] if e["kind"]["value"]=="circle"]
        geo=circle["geometry"]
        Check(circle["id"]==fields["circle"] and geo["radius"]==fields["radius_mm"] and
              2*geo["radius"]==fields["diameter_mm"] and
              [geo["center"]["x"],geo["center"]["y"]]==fields["center_local_mm"],"local circle differs")
        definition=step["definition"]
        if definition["$type"]=="HoleFeature":
            diameter=definition["diameter"]
            Check(diameter["unit"]=="mm" and diameter["value"]==fields["diameter_mm"],"hole diameter differs")
        else:
            Check(definition["object_data"]["native_class"]=="moSketchHole","unexpected hole class")
        frame=result.get("exact_frame",{})
        if frame.get("status")=="measured_source":
            Check(frame["source"]==entry["sha256"] and frame["owner"]==fields["owner"] and
                  frame["build"]==result["build"] and frame["checkpoint"] in
                  {e["checkpoint"] for e in result["build_evidence"]},"hole frame evidence differs")
        return dict(result,document=entry["document"])
    except (TypeError,KeyError,ValueError,OSError) as exc:
        return dict(status="held",reason=str(exc)[:240])
