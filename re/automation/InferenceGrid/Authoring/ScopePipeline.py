# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from collections import Counter, defaultdict
from pathlib import Path

from CycleContext import Load
from OperationFields import Require
from Records import digest
from RetainedCycle import ROOT, Publish
from CaptureTools.Catalogue.Recipes.RecipeRegistry import KRecipeBuilders


def Catalogue(settings, registry):
    taxonomy=Load(ROOT/"re/solidworks/PlannerCatalog/Sources/FeaturePlan.json")
    specs=Load(ROOT/"re/automation/FeatureRecipeSpecs.json")
    recipes=defaultdict(list)
    workers=settings["workers"]
    def Report(name):
        path=Path(workers[name]["progress"])
        return Load(path) if path.exists() else {}
    field=Report("operations")
    dimensions=Report("dimensions")
    recovered=Report("resolved")
    plans=Path(workers["experiments"]["receipts"]).parent
    queue={}
    for path in plans.glob("*/Plan.json"):
        for record in Load(path):
            if "cases" in record.get("evidence", {}):
                queue[record["recipe"]]=record
    for spec in specs["recipes"]:
        for scope in spec["entries"].get("solidworks",[]):
            key=spec.get("pair_recipe",spec["id"])
            plan=queue.get(key,{})
            retained=field.get("cases",{}).get(key,0)
            labels=[label for label in (key,"switch/"+key) if label in registry["rules"]]
            builder="solidworks" in KRecipeBuilders.get(key,{}).get("applications",())
            action="implement_capture" if not builder else "evaluate_admission"
            if retained:
                action="validate_retained"
            if plan.get("status") in ("held","missing_native_capability"):
                action=plan["status"]
            if labels:
                action="extend_verified_fields"
            recipes[scope].append(dict(recipe=key, action=action, cases=retained, projections=labels,
                capture=plan.get("status"), requirements=plan.get("requirements",[]),
                controls=spec.get("variations",[]), build=spec.get("build",[]), edit=spec.get("edit"),
                expected=spec.get("expect")))
    items={}
    for family in taxonomy["families"]:
        for scope in family["subfeatures"]:
            key=scope["id"]
            Require(key not in items,"duplicate feature identity")
            mapped=recipes[key]
            stage="needs_recipe"
            if mapped:
                stage="needs_capture" if not any(r["cases"] for r in mapped) else "retained"
            if any(r["projections"] for r in mapped):
                stage="partial_read"
            items[key]=dict(name=scope["name"], family=family["id"], stage=stage, recipes=mapped,
                prerequisites=family["dependencies"]+scope.get("dependencies",[]),
                acceptance=scope["acceptance"], options=scope["options"])
    holds=dimensions.get("held",{})
    resolved={key:entry for key,entry in recovered.get("active",{}).items()
              if key in registry["rules"] and key in holds}
    return dict(revision=settings["revision"], registry=digest(registry), total=len(items),
                stages=dict(Counter(r["stage"] for r in items.values())), scopes=items,
                open_dimension_holds=sorted(set(holds)-set(resolved)),
                recovered_measurements=sum(r["measurements"] for r in resolved.values()),
                native_acceptance="not_established")


def Refresh(settings, registry, output, state):
    queue=Catalogue(settings,registry)
    path=output/"Catalogue.json"
    if not path.exists() or Load(path)!=queue:
        Publish(path,queue)
    stages=queue["stages"]
    state["workers"]["catalogue"]=dict(state="research",summary=f"{queue['total']} scopes",
        detail=", ".join(f"{n} {key.replace('_',' ')}" for key,n in sorted(stages.items())))
    if "dimensions" in state["workers"]:
        report=Load(Path(settings["workers"]["dimensions"]["progress"]))
        extra=queue["recovered_measurements"]
        count=report.get("measurements",0)+extra
        state["workers"]["dimensions"]["summary"]=f"{count} lengths including {extra} recovered, {len(queue['open_dimension_holds'])} held"
