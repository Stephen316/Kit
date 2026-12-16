# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from contextlib import closing
from hashlib import sha256
from pathlib import Path
import re
import sqlite3
import struct
import sys
import time

from CycleContext import Context, Load
from OperationFields import Inputs, Require, Retained, Verify
from ReplayRetained import Object, ReadBundle, Result, SourceKey
from RetainedCycle import Publish, ReadBytes
from Records import digest


def Infer(row, plan):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    run, identity, _, history = row
    store = run / "Store"
    result = Result(store, history["jobs"][0], "capture.catalogue.solidworks.batch")
    proof = result["result"]["records"]["cases"][identity]
    descriptor = result["output_artifacts"][proof["bundle_artifact"]]
    files = ReadBundle(Object(store, descriptor["sha256"]), proof["archives"])
    examples = Retained(row)
    missing = {name for name in plan["bindings"].values() if any(name not in r["values"] for r in examples)}
    Require(missing, "no missing dimension")
    policy = {}
    for name in sorted(missing):
        field, = [k for k,v in plan["bindings"].items() if v == name and k.endswith("_m")]
        deltas = set()
        values = set()
        for item in examples:
            if name not in item["values"]:
                continue
            Verify(plan, [item])
            raw = files[item["file"]]
            doc = open_document(raw, source_format="solidworks.sldprt", strict=True,
                                include_brep=False, include_tessellation=False)
            owner, = [f for f in doc.feature_timeline if f.id == item["owner"]]
            span, = [s for s in owner.provenance.spans if s.record_kind == "feature-record"]
            data = SldprtArchive.from_bytes(raw).streams[span.stream]
            scalar = item["values"][name]
            needle = struct.pack("<d", scalar["value"])
            first, second = [m.start() for m in re.compile(re.escape(needle)).finditer(
                data, span.offset, span.offset + span.length)]
            Require(first == scalar["offset"] and scalar["stream"] == span.stream, "wrong discovery owner")
            deltas.add(second - first)
            values.add(item["observed"][field])
        Require(len(values) >= 2 and len(deltas) == 1, "no stable varying pair")
        policy[name], = deltas
    Verify(plan, Retained(row, policy))
    for name in policy:
        try:
            Verify(plan, Retained(row, {**policy, name: policy[name]+1}))
        except ValueError as exc:
            Require(str(exc) == "length copies changed", "invalid ownership control")
        else:
            raise ValueError("incorrect spacing accepted")
    return policy


def Recover(ctx, key, root, state):
    rows = ctx.recipes[key]
    original = Load(ctx.base / (key + ".json"))
    plan = original["plan"]
    Require(plan["recipe"] == key and plan["pins"] == ctx.fields["pins"], "unexpected parent plan")
    rejected = []
    for row in rows:
        path = ctx.base / (digest(dict(source=SourceKey(row), rule=plan)) + ".json")
        if path.exists() and Load(path).get("error") == "outside trained scope":
            Require(Load(path)["source"] == list(SourceKey(row)), "wrong withdrawal")
            rejected.append(row)
    discovery, = rejected
    candidate = dict(plan=plan, spacing=Infer(discovery, plan), discovery=SourceKey(discovery), pins=ctx.config["pins"])
    Publish(root / (key + ".candidate.json"), candidate)
    seen, archives = set(), set()
    affected = 0
    count = 0
    for row in [discovery] + [r for r in rows if r is not discovery]:
        ctx.check()
        source = list(SourceKey(row))
        receipt = root / (digest(dict(candidate=candidate, source=source)) + ".json")
        if not receipt.exists():
            trial = Retained(row, candidate["spacing"])
            verified = Verify(plan, trial)
            ctx.check()
            Publish(receipt, dict(source=source, rule=digest(candidate), fields=verified))
        record = Load(receipt)
        Require(record["source"] == source and record["rule"] == digest(candidate), "stale recovery")
        fields = record["fields"]
        checkpoint, = {f["checkpoint"] for f in fields}
        Require(checkpoint not in seen and len(fields) >= 3, "repeated or incomplete checkpoint")
        seen.add(checkpoint)
        for f in fields:
            Require(f["source"] not in archives, "repeated validation file")
            archives.add(f["source"])
            affected += int(any("mirror_delta" in v for v in f["fields"].values()))
        count += len(fields)
        state.update(current=key, compared=count, recovered=affected, updated=time.time())
        Publish(root / "Progress.json", state)
    Require(len(seen) == len(rows) >= 6 and affected, "incomplete coverage")
    return dict(candidate=candidate, cases=len(seen), files=count, recovered=affected)


def Run(ctx):
    ctx.sdk()
    root = ctx.folder / "Recovery"
    root.mkdir(exist_ok=True)
    with closing(sqlite3.connect(root / "Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        progress = Load(Path(ctx.fields["output"]) / "Progress.json")
        Require(progress["epoch"] == ctx.epoch, "wrong field epoch")
        state = dict(status="running", active={}, held={}, native_acceptance="not_established")
        for key, reason in progress["held"].items():
            if not key.startswith("extrude-") or reason != "outside trained scope":
                continue
            result = root / (key + ".json")
            if not result.exists():
                try:
                    record = dict(projection=Recover(ctx, key, root, state))
                except (KeyError, ValueError, TypeError) as error:
                    record = dict(error=str(error))
                ctx.check()
                Publish(result, record)
            record = Load(result)
            if "error" in record:
                state["held"][key] = record["error"]
            else:
                state["active"][key] = record["projection"]
        ctx.check()
        Publish(root / "Enabled.json", state["active"])
        state.update(status="drained", current=None, updated=time.time())
        Publish(root / "Progress.json", state)


def Project(ctx, key, source, build):
    ctx.sdk()
    index = ctx.folder / "Recovery/Enabled.json"
    entry = Load(index)[key]
    candidate = entry["candidate"]
    Require(entry["cases"] == len(ctx.recipes[key]) and candidate["pins"] == ctx.config["pins"]
            and candidate["plan"]["recipe"] == key, "wrong recovery scope")
    from OperationFields import Decode
    raw = ReadBytes(source)
    row = Inputs(raw, candidate["spacing"])
    fields = Decode(candidate["plan"], dict(row, build=build))
    ctx.check()
    Require(row == Inputs(raw, candidate["spacing"]) and Load(index)[key] == entry, "withdrawn or unstable")
    return dict(source=sha256(raw).hexdigest(), rule=digest(candidate), fields=fields, native_acceptance="not_established")


if __name__ == "__main__":
    context = Context(Path(sys.argv[1]))
    if len(sys.argv) == 2:
        Run(context)
    else:
        import json
        print(json.dumps(Project(context, sys.argv[2], Path(sys.argv[3]), sys.argv[4]), allow_nan=False))
