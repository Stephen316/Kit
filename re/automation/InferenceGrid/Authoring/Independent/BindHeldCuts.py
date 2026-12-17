# SPDX-License-Identifier: MIT
"""Relate a measured conditional cut to parked discovery controls, never qualification."""
from itertools import combinations
from pathlib import Path
import json
from hashlib import sha256
from ConditionalChallenge import CutTokens
from EvidenceRefill import Plan
from Records import digest


def BindControls(status, guard, proposal):
    result={}
    if proposal.get("contract")!="conditional-cut":
        return result
    matches=proposal["working_matches"]
    for entry in status["cohorts"]:
        held=status.get("retained_feature_holds",{}).get(entry["name"],[])
        if "family:extrude:cut-extrude" not in held or entry["mode"]!="discovery":
            continue
        rows=Plan(entry)["samples"]
        blocked=set()
        for prior in status["cohorts"]:
            if prior["name"]!=entry["name"]:
                for sample in Plan(prior)["samples"].values():
                    if sample["case"]["recipe"]=="P04":
                        blocked.update(CutTokens(sample["case"]))
        for path in (guard/"ProgressCapture").glob("*.json"):
            case=json.loads(path.read_bytes())["normalized"]
            if case["recipe"]=="P04":
                blocked.update(CutTokens(case))
        available={}
        collisions=[]
        for key,row in sorted(rows.items()):
            case=row["case"]
            if case["recipe"]!="P04" or row["feature"] not in held:
                continue
            tokens=CutTokens(case)
            if tokens & blocked:
                collisions.append(key)
                continue
            available[key]=(row,tokens)
        plans=[]
        for finding in proposal["findings"]:
            pin=finding["source"]
            observed=matches.get(pin)
            if not observed or observed["owner"]!=finding["object_id"] or observed["end_condition"]!=0:
                continue
            if sha256(Path(finding["working_path"]).read_bytes()).hexdigest()!=pin:
                raise ValueError("working cut source changed")
            pairs=[]
            for (left,(a,ta)),(right,(b,tb)) in combinations(available.items(),2):
                first,second=a["case"],b["case"]
                if not ta.isdisjoint(tb) or first["options"]!=second["options"]:
                    continue
                params=first["parameters"]
                other=second["parameters"]
                if params.keys()!=other.keys() or {k for k in params if params[k]!=other[k]}!={"depth_mm"}:
                    continue
                depth=params["cut_depth_mm"]
                if depth/1000!=observed["depth_m"] or depth>=min(params["depth_mm"],other["depth_mm"]):
                    continue
                pairs.append((abs(params["depth_mm"]-other["depth_mm"]),left,right))
            if not pairs:
                continue
            _,left,right=max(pairs)
            cases=[]
            for key in (left,right):
                selection=available[key][0]
                params=selection["case"]["parameters"]
                cases.append(dict(identity=key,selection=selection,
                    prediction=dict(blind_depth_m=params["cut_depth_mm"]/1000,
                                    edited_depth_m=(params["depth_mm"]+params["cut_depth_mm"])/2000,
                                    through_all_depth_m=None)))
            plans.append(dict(finding=finding,cases=cases,checkpoint=observed["checkpoint"],
                              test="vary parent depth while holding initial cut depth fixed"))
        unique={c["identity"]:c for plan in plans for c in plan["cases"]}
        result[entry["name"]]=dict(mode="discovery",capture_authorized=False,
            plan_sha256=entry["hashes"]["AuthoringPlan.json"],overlapping_controls=collisions,
            experiments={"P04":dict(cases=list(unique.values()),findings=[p["finding"] for p in plans])},
            tests=plans,evidence_sha256=digest(plans))
    return result
