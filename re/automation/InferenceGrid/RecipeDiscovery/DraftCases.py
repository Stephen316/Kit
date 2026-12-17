# SPDX-License-Identifier: MIT
"""Compile disjoint offline development inputs for unwritten catalogue routes."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from Records import digest


def CompileDrafts(inventory):
    if inventory["mode"]!="discovery" or inventory["catalogue_sha256"]!="4df47bdadbf583e8507d2746b4ffdc9e248d43116b1a74cb9c2fd74aae1448b1":
        raise ValueError("drafts require the original discovery catalogue")
    base=Path(__file__).resolve().parents[4]
    root=base/"re/solidworks/RecipeDrafts20261217"
    files=list((root/"Drafts").glob("*.draft.json"))+list((root/"Cases/Constraints").glob("*.json"))
    files.extend(root/"Cases"/(key+".json") for key in ("Variations","Invalid","Unparsed","HeldOut","Blocked"))
    files.extend(root/"Measurements"/(key+".json") for key in ("Definitions","PhaseDispositions","Gaps"))
    files.extend(root/key for key in ("Cases/CheckIndependence.py","Cases/ConstraintCases.py","Cases/CheckFeasibility.py","Measurements/CheckDrafts.py"))
    def Pins():
        pins={}
        for path in sorted(files):
            if path.resolve(strict=True)!=path or path.stat().st_size>8*1024*1024:
                raise ValueError("invalid offline recipe input")
            pins[path.relative_to(base).as_posix()]=sha256(path.read_bytes()).hexdigest()
        return pins
    pins=Pins()
    for tool in ("Cases/CheckIndependence.py","Measurements/CheckDrafts.py"):
        try:
            check=subprocess.run([sys.executable,"-E","-s","-B",root/tool],cwd=base,capture_output=True,timeout=120)
        except subprocess.TimeoutExpired as exc:
            raise ValueError(tool+" timed out") from exc
        if check.returncode:
            raise ValueError(tool+" refused draft inputs: "+(check.stdout+check.stderr).decode(errors="replace")[:400])
    def Read(relative):
        return json.loads((root/relative).read_bytes())
    positive=Read("Cases/Variations.json")["scopes"]
    negative=Read("Cases/Invalid.json")["scopes"]
    blocked=Read("Cases/Blocked.json")["scopes"]
    definitions=Read("Measurements/Definitions.json")["scopes"]
    missing={k for k,v in inventory["entries"].items() if v["status"]=="missing_written_recipe"}
    if set(positive)!=set(negative) or positive.keys() & blocked.keys() or positive.keys() | blocked.keys()!=missing or set(definitions)!=missing:
        raise ValueError("draft inputs and unwritten scopes differ")
    phases={"saved","reopened","edited","recomputed","restored"}
    entries={}
    for key in sorted(missing):
        checks=definitions[key]
        if any(c["scope_id"]!=key or c["phase"] not in phases for c in checks):
            raise ValueError("invalid measurement owner or phase")
        entry=dict(feature=key,measurement_count=len(checks),measurement_digest=digest(checks),
                   missing_phases=sorted(phases-{c["phase"] for c in checks}),capture_authorized=False)
        if key in blocked:
            entry.update(status="blocked",proof=blocked[key]["proof"])
        else:
            group=positive[key]
            entry.update(status="provisional",fixed=group["fixed"],controls=group["controls"],
                         variations=[dict(case_id=digest([key,group["fixed"],case]),values=case)
                                     for case in group["cases"]],refusals=negative[key]["cases"])
        entries[key]=entry
    if Pins()!=pins:
        raise ValueError("draft inputs changed during compilation")
    return dict(entries=entries,input_pins=pins,source_tree_sha256=digest(pins),
                provisional=len(positive),blocked=len(blocked),native_acceptance="not_established",
                variations=sum(len(v["cases"]) for v in positive.values()),capture_authorized=False)
