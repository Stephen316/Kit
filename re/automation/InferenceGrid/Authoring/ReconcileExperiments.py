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

from AdvanceChallenges import Compare
from CycleContext import Context, Load
from OperationFields import Decode, Inputs, Require
from ProgressCapture import ValidReport
from Records import digest
from RetainedCycle import Publish, ReadBytes


def Trial(ctx, folder, rule):
    admission=Load(folder/"Admission.json")
    request=Load(folder/"ProgressCaptureRequest.json")
    Require(admission["request"]==request and request["snapshot"]==ctx.snapshot
            and request["rule"]==digest(rule) and digest(request["case"])==folder.name
            and admission["revision"]==ctx.config["capture_revision"]
            and admission["host_sha256"]==ctx.config["host_sha256"],"wrong native admission")
    report=ValidReport(Load(folder/"Report.json"),folder,admission["normalized"])
    return Compare(ctx,folder,request,report,rule)


def Run(ctx):
    ctx.sdk()
    directory=Path(ctx.config["experiments"])
    with closing(sqlite3.connect(ctx.output/"Owner.sqlite3",timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        current=Load(directory/"Progress.json")
        Require(current["snapshot"]==ctx.snapshot and current["status"]=="drained","incomplete experiment")
        state=dict(status="applying",active={},held={},trigger=digest(current["outcomes"]),pins=ctx.config["pins"],
                   epoch=ctx.token,snapshot=ctx.snapshot,native_acceptance="not_established")
        index=ctx.folder/"Enabled.json"
        enabled={}
        Publish(ctx.output/"Progress.json",state)
        for token, summary in current["outcomes"].items():
            if summary["status"]!="held" or summary["reason"]!="outside trained scope":
                continue
            Require(len(token)==64 and set(token)<=set("0123456789abcdef"),"unsafe outcome")
            folder=directory/"Challenges"/token
            request=Load(folder/"ProgressCaptureRequest.json")
            if not request.get("paired"):
                continue
            key=request["recipe"]
            path=ctx.folder/(token+".repair.json")
            try:
                rule=ctx.rule(key)
                if not path.exists():
                    proof=Trial(ctx,folder,rule)
                    checks=[]
                    sources={item["source"] for item in proof["fields"]}
                    for root in ctx.config["controls"]:
                        root=Path(root)
                        for entry in Load(root/"Progress.json")["challenges"].values():
                            Require(entry["status"]=="verified","unverified challenge")
                            previous=root/entry["outcome"]
                            if Load(previous/"ProgressCaptureRequest.json")["case"]["recipe"]!=key:
                                continue
                            check=Trial(ctx,previous,rule)
                            Require(check==Load(previous/"Outcome.json"),"regressed previous challenge")
                            for item in check["fields"]:
                                Require(item["source"] not in sources,"duplicate challenge")
                                sources.add(item["source"])
                            checks.append(check)
                    Require(len(checks)>=2,"missing independent controls")
                    deltas={field["mirror_delta"] for check in checks for sample in check["fields"]
                            for field in sample["fields"].values() if "mirror_delta" in field}
                    delta,=deltas
                    paired=[sample for sample in proof["fields"] if any(v.get("paired") for v in sample["fields"].values())]
                    Require(len(paired)>=2 and all(all(v.get("paired") and v["mirror_delta"]==delta
                            for v in sample["fields"].values()) for sample in paired),"unproven mirror copies")
                    candidate=dict(plan=rule,delta=delta,pins=ctx.config["pins"])
                    ctx.check()
                    Publish(path,dict(candidate=candidate,trial=proof,controls=checks,previous=Load(folder/"Outcome.json")))
                record=Load(path)
                Require(record["candidate"]["plan"]==rule and record["trial"]["report"]==digest(Load(folder/"Report.json")),
                        "changed comparison")
                enabled[key]=dict(rule=record["candidate"],proof=path.name,receipt=sha256(ReadBytes(path)).hexdigest())
                state["active"][key]=dict(files=len(record["trial"]["fields"]),holdouts=len(record["controls"]),
                                           controls=sum(len(c["fields"]) for c in record["controls"]))
            except (ValueError,TypeError,KeyError) as exc:
                state["held"][key]=str(exc)
        ctx.check()
        Publish(index,enabled)
        state.update(status="drained",updated=time.time())
        Publish(ctx.output/"Progress.json",state)


def Project(ctx,key,source,build):
    ctx.sdk()
    index=ctx.folder/"Enabled.json"
    entry=Load(index)[key]
    path=ctx.folder/entry["proof"]
    candidate=entry["rule"]
    Require(path.resolve(strict=True).parent==ctx.folder and sha256(ReadBytes(path)).hexdigest()==entry["receipt"]
            and candidate==Load(path)["candidate"] and candidate["plan"]==ctx.rule(key),"stale proof")
    raw=ReadBytes(source)
    row=Inputs(raw)
    fields=Decode(candidate["plan"],dict(row,build=build))
    Require(all(not f.get("paired") or f["mirror_delta"]==candidate["delta"] for f in fields.values()),
            "inconsistent ownership")
    ctx.check()
    Require(row==Inputs(raw) and Load(index)[key]==entry and candidate["plan"]==ctx.rule(key),"unstable rule")
    return dict(source=sha256(raw).hexdigest(),rule=digest(candidate),fields=fields,native_acceptance="not_established")


if __name__=="__main__":
    ctx=Context(Path(sys.argv[1]))
    if len(sys.argv)==2:
        Run(ctx)
    else:
        print(json.dumps(Project(ctx,sys.argv[2],Path(sys.argv[3]),sys.argv[4]),allow_nan=False))
