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

from CompileLengths import Apply, Compile, Extract, Observe
from CycleContext import Context, Load
from OperationFields import Require, Retained
from ReplayRetained import SourceKey
from RetainedCycle import Publish, ReadBytes
from Records import digest


def Parent(ctx):
    parent = Load(ctx.guard / "Dimensions.json")
    Require(parent["pins"]["reader"] == ctx.config["pins"]["reader"], "reader mismatch")
    epoch = digest(dict(pins=parent["pins"], epoch=ctx.epoch))
    folder = Path(parent["output"]) / epoch
    report = Load(folder / "Progress.json")
    Require(report["pins"] == parent["pins"], "stale dimension report")
    return folder, report


def Trial(ctx, row):
    identity = list(SourceKey(row))
    path = ctx.folder / (digest(identity) + ".json")
    ctx.check()
    if not path.exists():
        samples = Retained(row, observer=Observe)
        ctx.check()
        data = dict(source=identity, samples=samples, pins=ctx.config["pins"])
        Publish(path, dict(result=data, digest=digest(data)))
    record = Load(path)
    data = record["result"]
    Require(record["digest"] == digest(data) and data["source"] == identity and data["pins"] == ctx.config["pins"],
            "stale case evidence")
    return data["samples"]


def Resolve(ctx, recipe, failure, report, progress):
    rows = ctx.recipes[recipe]
    index, = [i for i,r in enumerate(rows) if list(SourceKey(r)) == failure["source"]]
    Require(failure["reason"] == "unowned length" and index == report["cases"].get(recipe, 0),
            "unsupported hold")
    train = Trial(ctx, rows[index])
    rule = Compile(train)
    fit = 1
    rejected = []
    for row in rows[index+1:]:
        challenge = Trial(ctx, row)
        try:
            for sample in challenge:
                Apply(rule, sample["fields"], sample["build"], measured=True)
        except ValueError as exc:
            if str(exc) != "compiled ownership check failed":
                raise
            revised = Compile(train + challenge)
            Require(set(revised["code"]) == set(rule["code"]) and revised != rule, "no distinct refinement")
            for key, step in rule["code"].items():
                next_step = revised["code"][key]
                Require({**step, "copies":next_step["copies"]} == next_step
                        and set(next_step["copies"]) <= set(step["copies"]), "inconsistent ownership")
            rejected.append(dict(rule=rule, counterexample=SourceKey(row)))
            rule = revised
            train += challenge
            fit += 1
            continue
        break
    candidate = dict(rule=rule, recipe=recipe, origin=failure, pins=ctx.config["pins"], snapshot=ctx.snapshot,
                     rejected=rejected, fit=fit)
    for key, step in rule["code"].items():
        sample = next(s for s in train if key in s["fields"])
        fields = sample["fields"]
        for delta in step["copies"][1:]:
            changed = dict(fields)
            changed[key] = dict(fields[key], copies=[x for x in fields[key]["copies"] if x != delta])
            try:
                Apply(rule, changed, sample["build"])
            except ValueError as exc:
                Require(str(exc) == "compiled ownership check failed", "invalid copy challenge")
            else:
                raise ValueError("lost copy went undetected")
    Publish(ctx.folder / (recipe+".candidate.json"), candidate)
    sources, checkpoints = set(), set()
    values = {k:set() for k in rule["code"]}
    holdouts = {k:set() for k in rule["code"]}
    files = measurements = projected = 0
    record_reads = 0
    receipts = []
    remaining = rows[index:]
    for i, row in enumerate(remaining):
        samples = Trial(ctx, row)
        checkpoint, = {s["checkpoint"] for s in samples}
        Require(checkpoint not in checkpoints and len(samples)>=3, "missing disjoint evidence")
        checkpoints.add(checkpoint)
        local = {k:set() for k in values}
        for sample in samples:
            Require(sample["source"] not in sources, "duplicate validation save")
            sources.add(sample["source"])
            fields = Apply(rule, sample["fields"], sample["build"], measured=True)
            for k, item in fields.items():
                local[k].add(item["value"])
            record_reads += sum(sample["fields"][k]["recovered_from_record"] for k in fields)
            projected += len(fields)
            files += 1
            measurements += len(sample["fields"])
        for k, observed in local.items():
            if i < fit:
                values[k].update(observed)
            elif len(observed) >= 2 and observed.isdisjoint(values[k]):
                holdouts[k].add(checkpoint)
        receipts.append(dict(identity=list(SourceKey(row)), proof=digest(samples)))
        progress.update(current=recipe, checked=files, updated=time.time())
        Publish(ctx.output/"Progress.json", progress)
    Require(all(len(h)>=2 for h in holdouts.values()), "need two independently varied holdouts")
    Require(Parent(ctx)[1]["held"].get(recipe) == failure, "withdrawal changed")
    return dict(candidate=candidate, prefix=index, cases=len(rows), files=files, measurements=measurements,
                holdouts={k:len(v) for k,v in holdouts.items()}, projected=projected, record_reads=record_reads, receipts=receipts)


def Valid(entry, ctx, recipe):
    candidate = entry["candidate"]
    Require(len(entry["receipts"]) + entry["prefix"] == entry["cases"]
            and [r["identity"] for r in entry["receipts"]] == [list(SourceKey(r)) for r in ctx.recipes[recipe][entry["prefix"]:]],
            "incomplete resolution proof")
    Require(candidate["recipe"] == recipe and candidate["pins"] == ctx.config["pins"]
            and candidate["snapshot"] == ctx.snapshot and entry["cases"] == len(ctx.recipes[recipe])
            and entry["holdouts"] and min(entry["holdouts"].values()) >= 2
            and Parent(ctx)[1]["held"].get(recipe) == candidate["origin"], "stale projection")
    for receipt in entry["receipts"]:
        trial = Load(ctx.folder / (digest(receipt["identity"])+".json"))["result"]
        Require(trial["source"] == receipt["identity"] and digest(trial["samples"]) == receipt["proof"],
                "changed validation evidence")
    return candidate["rule"]


def Run(ctx):
    ctx.sdk()
    with closing(sqlite3.connect(ctx.output/"Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        _, parent = Parent(ctx)
        state = dict(status="learning", held={}, active={}, pins=ctx.config["pins"], snapshot=ctx.snapshot,
                     epoch=ctx.token, trigger=digest(parent["held"]), native_acceptance="not_established")
        index = ctx.folder/"Enabled.json"
        registry = {}
        Publish(ctx.output/"Progress.json", state)
        for key, failure in sorted(parent["held"].items()):
            ctx.check()
            request = digest(dict(recipe=key, failure=failure, epoch=ctx.token))
            result = ctx.folder / (request+".resolution.json")
            try:
                if not result.exists():
                    proof = Resolve(ctx, key, failure, parent, state)
                    ctx.check()
                    Publish(result, dict(proof=proof))
                decision = Load(result)
                if "error" in decision:
                    state["held"][key] = decision["error"]
                    continue
                entry = decision["proof"]
                rule = Valid(entry,ctx,key)
                registry[key] = dict(rule=rule, proof=result.name, sha256=sha256(ReadBytes(result)).hexdigest())
                state["active"][key] = {k:entry[k] for k in ("files","measurements","projected","record_reads","cases","holdouts")}
            except (ValueError, KeyError, TypeError, AttributeError, BadZipFile) as exc:
                state["held"][key] = str(exc)
                if not result.exists():
                    Publish(result, dict(error=str(exc), source=failure))
            ctx.check()
            Publish(index, registry)
        ctx.check()
        Publish(index, registry)
        state.update(status="drained", current=None, updated=time.time())
        Publish(ctx.output/"Progress.json", state)


def Project(ctx, key, source, build):
    ctx.sdk()
    index = ctx.folder/"Enabled.json"
    entry = Load(index)[key]
    proof = ctx.folder / entry["proof"]
    Require(proof.resolve(strict=True).parent == ctx.folder and sha256(ReadBytes(proof)).hexdigest() == entry["sha256"],
            "projection proof changed")
    rule = Valid(Load(proof)["proof"], ctx, key)
    Require(rule == entry["rule"], "rule changed")
    raw = ReadBytes(source)
    fields = Apply(rule, Extract(raw), build)
    Require(fields and fields == Apply(rule, Extract(raw), build) and Load(index).get(key)==entry,
            "unsupported or withdrawn projection")
    ctx.check()
    return dict(source=sha256(raw).hexdigest(), fields=fields, rule=digest(rule), native_acceptance="not_established")


if __name__ == "__main__":
    context = Context(Path(sys.argv[1]))
    if len(sys.argv)==2:
        Run(context)
    else:
        print(json.dumps(Project(context,sys.argv[2],Path(sys.argv[3]),sys.argv[4]),allow_nan=False))
