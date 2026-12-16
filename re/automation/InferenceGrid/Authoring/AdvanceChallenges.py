# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
import math
from pathlib import Path
import sqlite3
import sys
import time

from CycleContext import Context, Load
from OperationFields import Examples, Require, Verify
from ProgressCapture import Capture
from Records import digest
from RetainedCycle import Publish, ReadBytes


def Discriminators(ctx):
    for recipe, angles, reason in (
        ("revolve-midplane", {"angle_deg": 73.1234}, "fractional angle versus two decimal display precision"),
        ("revolve-two-direction", {"angle1_deg": 71.251, "angle2_deg": 71.253}, "distinct angles sharing a label"),
    ):
        planned = [r[2]["case"]["parameters"] for r in ctx.recipes[recipe]]
        if not planned:
            continue
        if recipe == "revolve-midplane":
            if any(not math.isclose(round(v["angle_deg"], 2), v["angle_deg"]) for v in planned):
                continue
        elif any(v["angle1_deg"] != v["angle2_deg"] and round(v["angle1_deg"],2) == round(v["angle2_deg"],2)
                 for v in planned):
            continue
        yield dict(snapshot=ctx.snapshot, case=dict(recipe=recipe, parameters=dict(angles, height_mm=145.7944)),
                   discriminator=reason, examined=len(planned))


def Compare(ctx, folder, request, report, plan):
    recipe = request["case"]["recipe"]
    m = report["measurements"]
    Require(report["case"] == m["configured_case"] and report["case"]["recipe"] == recipe
            and report["verification_mode"] == "fresh_process"
            and all(report["case"]["parameters"][k] == v for k,v in request["case"]["parameters"].items()),
            "unexpected discriminator")
    files = {}
    for entry in report["archives"]:
        path = Path(entry["path"]).resolve(strict=True)
        Require(path.is_relative_to(folder / "Native") and path.name == entry["file"], "invalid new archive")
        files[path.name] = ReadBytes(path)
    rows = Examples(m, files, digest(report))
    solved = Verify(plan, rows)
    Require(len(solved) == len(files) >= 3 and ctx.rule(recipe) == plan, "incomplete challenge")
    primary, = [r for r in rows if r["file"].endswith("-baseline-a.SLDPRT")]
    params = request["case"]["parameters"]
    for field in plan["bindings"]:
        start = params["angle_deg" if recipe == "revolve-midplane" else field.replace("_rad", "_deg")]
        measured = math.degrees(primary["observed"][field])
        Require(math.isclose(measured, start, abs_tol=1e-8)
                and abs(measured - round(measured, 2)) > 1e-5
                and len({r["observed"][field] for r in rows}) >= 2, "uninformative angle control")
    if len(plan["bindings"]) == 2:
        first, second = (math.degrees(primary["observed"][key]) for key in ("angle1_rad","angle2_rad"))
        Require(first != second and round(first,2) == round(second,2), "display control missing")
        try:
            Verify(dict(plan, bindings={"angle1_rad":"D2", "angle2_rad":"D1"}), rows)
        except ValueError as exc:
            Require("independent operation mismatch" in str(exc), "invalid swap control")
        else:
            raise ValueError("swapped directions passed")
    return dict(status="verified", rule=digest(plan), report=digest(report), fields=solved,
                gain=request["discriminator"], native_acceptance="not_established")


def Advance(ctx):
    ctx.sdk()
    directory = ctx.output / "Challenges"
    directory.mkdir(exist_ok=True)
    with closing(sqlite3.connect(directory / "Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        progress = directory / "Progress.json"
        state = dict(status="running", challenges={}, available=1, reader=ctx.config["pins"]["reader"])
        for request in Discriminators(ctx):
            ctx.check()
            recipe = request["case"]["recipe"]
            goal = digest(request["case"])
            folder = directory / goal
            folder.mkdir(exist_ok=True)
            result = folder / "Outcome.json"
            if state["available"] < 1:
                break
            plan = ctx.rule(recipe)
            state.update(current=recipe, available=0)
            Publish(progress, state)
            if result.exists():
                outcome = Load(result)
                if outcome["status"] == "verified":
                    Require(outcome["rule"] == digest(plan) and outcome["report"] == digest(Load(folder / "Report.json"))
                            and outcome["gain"] == request["discriminator"], "stale capture credit")
            else:
                try:
                    request["rule"] = digest(plan)
                    report = Capture(ctx.path, folder, request)
                    ctx.check()
                    outcome = Compare(ctx, folder, request, report, plan)
                except (KeyError, ValueError, TypeError, OSError) as exc:
                    outcome = dict(status="held", error=str(exc), rule=digest(plan))
                Publish(result, outcome)
            state["challenges"][recipe] = dict(outcome=goal, status=outcome["status"],
                files=len(outcome.get("fields", [])), reason=outcome.get("error", outcome.get("gain")))
            state["available"] = int(outcome["status"] == "verified")
            state["updated"] = time.time()
            Publish(progress, state)
        state.update(status="drained" if state["available"] else "held", current=None)
        Publish(progress, state)


if __name__ == "__main__":
    Advance(Context(Path(sys.argv[1])))
