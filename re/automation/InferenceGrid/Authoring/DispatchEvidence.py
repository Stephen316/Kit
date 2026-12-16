# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
import json
import math
from pathlib import Path
import sqlite3
import sys
import time

from AdvanceChallenges import Compare
from CycleContext import Context, Load
from ExperimentPlan import Admission, Plan
from OperationFields import Require
from ProgressCapture import Capture
from Records import digest
from RetainedCycle import Publish


def Trigger(settings):
    states = {}
    for key,path in settings["inputs"].items():
        if Path(path).exists():
            state = Load(Path(path))
            states[key] = dict(held=state.get("held",{}), finished=state["status"]=="drained",
                               active=sorted(state.get("active",state.get("rules",{}))))
    return digest(states)


def Paired(ctx):
    parent = Path(ctx.config["inputs"]["arcs"])
    progress = Load(parent)
    if progress["status"]!="drained" or progress["available"]!=1:
        return
    recipe = "revolve-two-direction"
    rule = ctx.rule(recipe)
    history = [r[2]["case"] for r in ctx.recipes[recipe]]
    for root in (Path(ctx.config["prior_challenges"]), parent.parent):
        for result in Load(root/"Progress.json")["challenges"].values():
            Require(result["status"]=="verified","unverified predecessor")
            folder = root/result["outcome"]
            case = Load(folder/"Report.json")["case"]
            if case["recipe"] == recipe:
                history.append(case)
    for path in Path(ctx.fields["output"]).glob("Crossed*/Admission.json"):
        case = Load(path)["case"]
        if case["recipe"]==recipe:
            history.append(case)
    names = sorted(field.replace("_rad","_deg") for field in rule["bindings"])
    if len(names)!=2 or len(set(rule["bindings"].values()))!=2:
        return
    left,right=names
    for case in history:
        variants = [case["parameters"]] + [e["parameters"] for e in case.get("options",{}).get("program",{}).get("edits",[])]
        if any(math.isclose(v[left],v[right],rel_tol=0,abs_tol=1e-10) for v in variants):
            return
    previous=progress["challenges"][recipe+"/angle2_rad"]
    folder=parent.parent/previous["outcome"]
    control=Load(folder/"ProgressCaptureRequest.json")
    Require(control["snapshot"]==ctx.snapshot and control["major"]=="angle2_rad"
            and control["rule"]==digest(rule) and digest(control["case"])==folder.name
            and Compare(ctx,folder,control,Load(folder/"Report.json"),rule)==Load(folder/"Outcome.json"),
            "invalid capture credit")
    params=dict(control["case"]["parameters"])
    params[right]=params[left]
    Require(0 < params[left] < 160, "unsafe total sweep")
    request=dict(snapshot=ctx.snapshot, recipe=recipe, case=dict(recipe=recipe,parameters=params),
                 rule=digest(rule), paired=True, parent=folder.name, examined=len(history),
                 discriminator="equal baseline, independent edits versus shared parameter alias")
    status,reason=Admission(ctx,request,json.loads(ctx.raw))
    if status!="native_ready":
        request.pop("case")
    return dict(request,status=status,requirements=[reason])


def Execute(ctx, request):
    root=ctx.output/"Challenges"/digest(request["case"])
    root.mkdir(parents=True,exist_ok=True)
    target=root/"Outcome.json"
    if target.exists():
        return Load(target)
    ctx.check()
    try:
        status,reason=Admission(ctx,request,json.loads(ctx.raw))
        Require(status=="native_ready",reason)
        plan=ctx.rule(request["recipe"])
        Require(digest(plan)==request["rule"],"stale experiment")
        report=Capture(ctx.path,root,request)
        ctx.check()
        result=Compare(ctx,root,request,report,plan)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        result=dict(status="held",reason=str(exc))
    Publish(target,result)
    return result


def Advice(ctx, plans):
    path = Path(ctx.config["inputs"]["switches"])
    if not path.exists():
        return {}
    state=Load(path)
    if state["status"]!="drained":
        return {}
    proposals={}
    for key, gaps in state["held"].items():
        if not isinstance(gaps,dict) or not any(g["reason"]=="ambiguous" for g in gaps.values()):
            continue
        options=[plan for plan in plans if plan["recipe"]==key]
        if not options or any(p["status"] in ("held","native_ready","missing_native_capability") for p in options):
            continue
        if key not in state["active"] or state["active"][key]["holdouts"]+2 != len(ctx.recipes[key]):
            continue
        from ResolveAdvice import Suggest
        counts=dict(discovery_cases=2,holdout_cases=state['active'][key]['holdouts'],varied_fields=len(gaps),
                    candidate_count=max(g["candidates"] for g in gaps.values()))
        result=Suggest(ctx,dict(feature=key,field_kind="operation",reason="ambiguous",status="held",
                                deterministic_exhausted=True,native_exhausted=True,counts=counts))
        Publish(ctx.folder/(key+".proposal.json"),result)
        proposals[key]=result["status"]
    return proposals


def Run(ctx):
    with closing(sqlite3.connect(ctx.output/"Owner.sqlite3",timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        trigger=Trigger(ctx.config)
        status=dict(status="planning",trigger=trigger,snapshot=ctx.snapshot,native_acceptance="not_established")
        progress=ctx.output/"Progress.json"
        Publish(progress,status)
        path=ctx.folder/"Plan.json"
        plans=Plan(ctx)
        paired=Paired(ctx)
        if paired:
            plans.append(paired)
        Publish(path,plans)
        ready=[p for p in plans if p["status"]=="native_ready"]
        status.update(planned=len(plans),attempted=sum(p["status"]=="attempted" for p in plans),outcomes={})
        for result_path in (ctx.output/"Challenges").glob("*/Outcome.json"):
            result=Load(result_path)
            status["outcomes"][result_path.parent.name]=dict(status=result["status"],
                files=len(result.get("fields",[])),reason=result.get("reason",result.get("gain")))
        if any(o["status"]!="verified" for o in status["outcomes"].values()):
            ready=[]
        for request in ready:
            result=Execute(ctx,request)
            status["outcomes"][digest(request["case"])]=dict(status=result["status"],
                files=len(result.get("fields",[])),reason=result.get("reason",result.get("gain")))
            Publish(progress,status)
            if result["status"]!="verified":
                break
        ctx.check()
        status.update(advice=Advice(ctx,plans),status="drained",updated=time.time())
        Publish(progress,status)


if __name__=="__main__":
    Run(Context(Path(sys.argv[1])))
