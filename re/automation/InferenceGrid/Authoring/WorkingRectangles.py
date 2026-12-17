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
