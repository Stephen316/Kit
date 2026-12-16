# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
import time
from zipfile import BadZipFile

from CycleContext import Context, Load
from ExtendFields import Check, Decode, FIELDS, Learn
from OperationFields import Require
from ReplayRetained import ReadBytes, SourceKey
from RetainedCycle import Publish
from Records import digest


def LearnPass(ctx):
    ctx.sdk()
    directory = ctx.folder
    with closing(sqlite3.connect(ctx.output / "Learning.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        progress = ctx.output / "Learning.json"
        status = dict(status="learning", epoch=ctx.token, pins=ctx.config["pins"], active={},
                      held={}, checked=0, updated=time.time(), native_acceptance="not_established")
        operations = Load(ctx.base / "Active.json")
        active = {}
        index = directory / "Enabled.json"
        recipes = sorted(ctx.recipes, key=lambda key: (len(ctx.recipes[key]), key))
        selection = ctx.config.get("recipes")
        if selection is not None:
            Require(isinstance(selection, list) and selection and set(selection) <= FIELDS.keys()
                    and set(selection) <= set(recipes), "invalid learning scope")
            recipes = [key for key in recipes if key in selection]
        for key in recipes:
            if key in operations:
                continue
            if key not in FIELDS:
                status["held"][key] = "no independently measured field adapter"
                continue
            ctx.check()
            rows = ctx.recipes[key]
            receipt = directory / (key + ".learned.json")
            withdrawn = directory / (key + ".withdrawn.json")
            if withdrawn.exists():
                status["held"][key] = Load(withdrawn)["error"]
                continue
            status.update(current=key, updated=time.time())
            Publish(progress, status)
            report = Load(receipt) if receipt.exists() else Learn(key, rows[:6], directory)
            ctx.check()
            if report["status"] != "active":
                status["held"][key] = report.get("reason", "insufficient controls")
                continue
            rule = report["rule"]
            Require(rule["recipe"] == key and report["validation_cases"] >= 2
                    and report["evidence"] and [entry["source"] for entry in report["evidence"]]
                    == [list(SourceKey(r)) for r in rows[1:6]], "wrong learning evidence")
            active[key] = dict(rule=rule, receipt=sha256(ReadBytes(receipt)).hexdigest())
            status["active"][key] = dict(fields=list(rule["bindings"]), holdouts=report["validation_cases"],
                                         verified_files=report["validated_files"])
            Publish(index, active)
            Publish(progress, status)
        Publish(index, active)
        status["status"] = "applying"
        for i in range(6, max((len(ctx.recipes[k]) for k in active), default=0)):
            for key, entry in list(active.items()):
                if i >= len(ctx.recipes[key]):
                    continue
                ctx.check()
                row = ctx.recipes[key][i]
                rule = entry["rule"]
                source = list(SourceKey(row))
                receipt = directory / (digest(dict(source=source, rule=rule)) + ".json")
                try:
                    if not receipt.exists():
                        projections = Check(rule, row)
                        ctx.check()
                        Publish(receipt, dict(source=source, fields=projections, rule=digest(rule)))
                    data = Load(receipt)
                    Require(data["source"] == source and data["rule"] == digest(rule)
                            and data["fields"], "changed comparison")
                    status["checked"] += len(data["fields"])
                    status["active"][key]["verified_files"] += len(data["fields"])
                except (KeyError, TypeError, ValueError, OSError, BadZipFile) as exc:
                    del active[key]
                    del status["active"][key]
                    status["held"][key] = str(exc)
                    Publish(index, active)
                    Publish(directory / (key + ".withdrawn.json"), dict(error=str(exc), source=source))
                status.update(current=key, updated=time.time())
                Publish(progress, status)
        status.update(status="drained", current=None, updated=time.time())
        Publish(progress, status)
        Advice(ctx, status)


def Project(ctx, key, source, build):
    ctx.sdk()
    entry = Load(ctx.folder / "Enabled.json")[key]
    receipt = ctx.folder / (key + ".learned.json")
    Require(sha256(ReadBytes(receipt)).hexdigest() == entry["receipt"]
            and Load(receipt)["rule"] == entry["rule"], "rule evidence changed")
    raw = ReadBytes(source)
    result = Decode(entry["rule"], raw, build)
    Require(result == Decode(entry["rule"], raw, build)
            and Load(ctx.folder / "Enabled.json").get(key) == entry, "withdrawn or unstable rule")
    return dict(source=sha256(raw).hexdigest(), fields=result, rule=digest(entry["rule"]),
                native_acceptance="not_established")


def Advice(ctx, status):
    for key in sorted(set(FIELDS) & status["held"].keys()):
        ctx.check()
        withdrawn = ctx.folder / (key + ".withdrawn.json")
        if not withdrawn.exists():
            continue
        failure = Load(withdrawn)
        if failure.get("error") != "independent measured scalar differs":
            continue
        record = Load(ctx.folder / (key + ".learned.json"))
        if record.get("validation_cases", 0) < 2:
            continue
        from LastResort import Advise
        from ProgressCapture import SUPPORTED
        if key in SUPPORTED:
            continue
        proof = dict(status="held", reason="refuted", feature=key, deterministic_exhausted=True,
                     native_exhausted=True, source=failure["source"], rule=digest(record["rule"]),
                     counts=dict(discovery_cases=record["training_cases"], holdout_cases=record["validation_cases"],
                                 varied_fields=len(record["bindings"]), candidate_count=1))
        path = ctx.folder / (key + ".refuted.json")
        Publish(path, proof)
        finding = dict(proof, evidence_path=path.name, evidence_sha256=sha256(ReadBytes(path)).hexdigest())
        proposal = Advise(ctx.path, ctx.folder, finding)
        Publish(ctx.folder / (key + ".advice.json"), proposal)


if __name__ == "__main__":
    context = Context(Path(sys.argv[1]))
    if len(sys.argv) == 2:
        LearnPass(context)
    else:
        print(json.dumps(Project(context, sys.argv[2], Path(sys.argv[3]), sys.argv[4]), allow_nan=False))
