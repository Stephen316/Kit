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
from OperationFields import Require, Retained
from ReplayRetained import SourceKey
from RetainedCycle import Publish, ReadBytes
from Records import digest
from SwitchCounterexamples import Resolve, ValidateGroups


def Features(raw, names):
    from convert import open_document
    from convert.adapters.solidworks import SldprtArchive
    doc = open_document(raw, source_format="solidworks.sldprt", strict=True,
                        include_brep=False, include_tessellation=False)
    stream = "Contents/Config-0-ResolvedFeatures"
    data = SldprtArchive.from_bytes(raw).streams[stream]
    result = {}
    for name in names:
        feature, = [f for f in doc.feature_timeline if f.name == name]
        spans = [s for s in feature.provenance.spans if s.record_kind == "feature-record" and s.stream == stream]
        record = b""
        if spans:
            span, = spans
            Require(0 < span.length <= 1024*1024 and 0 <= span.offset <= len(data)-span.length, "invalid owner")
            record = data[span.offset:span.offset+span.length]
        a = feature.attributes
        scope = {k:a.get(k) for k in ("native_type","family_code","operation_code")}
        values = {k:a[k] for k in ("direction_code","direction_multiplier","termination_code")
                  if type(a.get(k)) is int}
        result[name] = dict(scope=scope, values=values, data=record)
    return result


def Observe(raw, reopened):
    truth = {}
    for f in reopened["feature_tree"]:
        op = f.get("operation")
        if not isinstance(op,dict):
            continue
        flags = {k:v for k,v in op.items() if type(v) is bool}
        if flags:
            Require(f["name"] not in truth and not f["suppressed"] and not f["error_code"]
                    and not f["warning"], "unreliable operation")
            truth[f["name"]] = flags
    return dict(truth=truth, inputs=Features(raw,truth) if truth else {})


def Candidates(rows, name, field):
    observations = [s["truth"][name][field] for s in rows]
    features = [s["inputs"][name] for s in rows]
    scope = features[0]["scope"]
    Require(scope["native_type"] and all(f["scope"] == scope for f in features), "changed owner family")
    rules = []
    for key in sorted(set.intersection(*(set(f["values"]) for f in features))):
        values = {flag:{f["values"][key] for f,v in zip(features,observations) if flag==v} for flag in (True,False)}
        if len(values[True]) == len(values[False]) == 1 and values[True] != values[False]:
            rules.append(dict(attribute=key, on=values[True].pop(), off=values[False].pop()))
    if rules:
        return rules,scope
    size = min(len(f["data"]) for f in features)
    for edge in ("start","end"):
        same = (1 << (size*8))-1
        opposite = same
        for feat,expected in zip(features,observations):
            data = feat["data"] if edge=="start" else feat["data"][::-1]
            bits = int.from_bytes(data[:size],"little")
            same &= bits if expected else ~bits
            opposite &= ~bits if expected else bits
        for mask,flip in ((same,False),(opposite,True)):
            Require(mask.bit_count() <= 128, "too many candidate bits")
            while mask:
                bit = (mask & -mask).bit_length()-1
                offset = bit//8 if edge=="start" else -(bit//8+1)
                if edge=="end" and all(len(f["data"])==size for f in features):
                    break
                rules.append(dict(offset=offset, mask=1<<(bit%8), flip=flip))
                mask &= mask-1
    return rules,scope


def Predict(step, feat):
    if "consensus" in step:
        votes = {Predict(check,feat) for check in step["consensus"]}
        Require(len(votes)==1, "typed switch disagreement")
        return votes.pop()
    if "attribute" in step:
        v=feat["values"][step["attribute"]]
        Require(v in (step["on"],step["off"]), "unseen switch code")
        return v == step["on"]
    Require(-len(feat["data"]) <= step["offset"] < len(feat["data"]), "missing switch byte")
    return bool(feat["data"][step["offset"]] & step["mask"]) != step["flip"]


def Learn(rows):
    build, = {s["build"] for s in rows}
    rules, held = {}, {}
    for name, flags in rows[0]["truth"].items():
        for field in sorted(flags):
            if not all(field in s["truth"].get(name,{}) for s in rows):
                continue
            if len({s["truth"][name][field] for s in rows}) != 2:
                continue
            key = field+"@"+name
            candidates,scope = Candidates(rows,name,field)
            if len(candidates)>1 and all("attribute" in c for c in candidates):
                candidates=[dict(consensus=candidates)]
            if len(candidates)!=1:
                held[key]=dict(reason="ambiguous" if candidates else "unresolved", candidates=len(candidates),
                               alternatives=candidates, owner=name, field=field, scope=scope)
                continue
            step, = candidates
            rules[key] = dict(step=step, owner=name, field=field, scope=scope)
    return dict(build=build, rules=rules),held


def Decode(rule, features, build):
    Require(build==rule["build"], "wrong switch build")
    result={}
    for key, binding in rule["rules"].items():
        feature=features[binding["owner"]]
        Require(feature["scope"]==binding["scope"], "wrong switch owner")
        result[key]=Predict(binding["step"],feature)
    return result


def VerifyTrial(rule, samples):
    observations = []
    for s in samples:
        fields = Decode(rule,s["inputs"],s["build"])
        for key,binding in rule["rules"].items():
            Require(fields[key] is s["truth"][binding["owner"]][binding["field"]], "switch refuted")
        observations.append(dict(source=s["source"], fields=fields))
    for k in rule["rules"]:
        Require(len({o["fields"][k] for o in observations})==2, "missing switch control")
    return observations


def Discover(ctx,key,rows):
    discovery=Retained(rows[0],observer=Observe)
    rule,held=Learn(discovery)
    samples_by_case={0:discovery}
    fit=1
    resolution=[]
    if held and len(rows)>=5:
        fit=len(rows)-3
        for i in range(1,fit):
            ctx.check()
            samples_by_case[i]=Retained(rows[i],observer=Observe)
        ValidateGroups(list(samples_by_case.values()),rule["build"])
        rule,held,resolution=Resolve(rule,held,[samples_by_case[i] for i in range(1,fit)],Predict)
    discovery_proof = [dict(source=list(SourceKey(rows[i])),
                            checkpoint=samples[0]["checkpoint"],
                            archives=sorted(s["source"] for s in samples))
                       for i,samples in sorted(samples_by_case.items())]
    reserved_sources = [list(SourceKey(row)) for row in rows[fit:]]
    if not rule["rules"]:
        return dict(status="held" if held else "constant", gaps=held, resolution=resolution,
                    discovery_cases=fit, discovery_proof=discovery_proof,
                    reserved_sources=reserved_sources, reserved_holdouts=len(rows)-fit)
    for binding in rule["rules"].values():
        step=binding["step"]
        if "consensus" in step:
            first=step["consensus"][0]
            feat=discovery[0]["inputs"][binding["owner"]]
            flipped=first["off"] if Predict(step,feat) else first["on"]
            try:
                Predict(step,dict(feat,values={**feat["values"],first["attribute"]:flipped}))
            except ValueError as exc:
                Require(str(exc)=="typed switch disagreement","invalid switch control")
            else:
                raise ValueError("conflicting attributes accepted")
    Publish(ctx.folder/(key+".candidate.json"),rule)
    receipts=[]
    sources=set()
    checkpoints=set()
    for i,row in enumerate(rows):
        ctx.check()
        identity=list(SourceKey(row))
        path=ctx.folder/(digest(dict(source=identity,rule=rule))+".json")
        if not path.exists():
            samples=samples_by_case[i] if i in samples_by_case else Retained(row,observer=Observe)
            checkpoint,={s["checkpoint"] for s in samples}
            proof=VerifyTrial(rule,samples)
            ctx.check()
            Publish(path,dict(source=identity,rule=digest(rule),checkpoint=checkpoint,files=proof))
        record=Load(path)
        Require(record["source"]==identity and record["rule"]==digest(rule),"stale switch comparison")
        Require(record["checkpoint"] not in checkpoints and len(record["files"])>=3, "repeated switch checkpoint")
        checkpoints.add(record["checkpoint"])
        for s in record["files"]:
            Require(s["source"] not in sources, "duplicate switch control")
            sources.add(s["source"])
        receipts.append(record)
    Require(len(receipts)>=4,"insufficient switch holdouts")
    Require(len(receipts)-fit>=3,"insufficient independent switch holdouts")
    return dict(status="active",rule=rule,gaps=held,proof=receipts,holdouts=len(receipts)-fit,
                discovery_cases=fit,discovery_proof=discovery_proof,
                reserved_sources=reserved_sources,resolution=resolution,
                files=sum(len(r["files"]) for r in receipts[fit:]))


def Run(ctx):
    ctx.sdk()
    with closing(sqlite3.connect(ctx.output/"Owner.sqlite3", timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        state=dict(status="learning",epoch=ctx.token,pins=ctx.config["pins"],active={},held={},constant=[],
                   native_acceptance="not_established")
        index=ctx.folder/"Enabled.json"
        enabled={}
        for key,rows in sorted(ctx.recipes.items(),key=lambda pair:(len(pair[1]),pair[0])):
            ctx.check()
            Require(Path(key).name==key and key.isascii(), "invalid recipe")
            state.update(current=key,updated=time.time())
            Publish(ctx.output/"Progress.json",state)
            receipt=ctx.folder/(key+".switches.json")
            if not receipt.exists():
                try:
                    record=Discover(ctx,key,rows)
                except (KeyError,ValueError,TypeError,AttributeError,BadZipFile) as exc:
                    record=dict(status="held",reason=str(exc))
                ctx.check()
                Publish(receipt,record)
            record=Load(receipt)
            if record["status"]=="active":
                Require([p["source"] for p in record["proof"]]==[list(SourceKey(r)) for r in rows], "changed roster")
                enabled[key]=dict(rule=record["rule"],receipt=sha256(ReadBytes(receipt)).hexdigest())
                state["active"][key]=dict(files=record["files"], holdouts=record["holdouts"],
                                         fields=sorted(record["rule"]["rules"]))
                Publish(index,enabled)
            elif record["status"]=="constant":
                state["constant"].append(key)
            if record.get("gaps") or record["status"]=="held":
                state["held"][key]=record.get("gaps") or record.get("reason")
        Publish(index,enabled)
        state.update(status="drained",current=None,updated=time.time())
        Publish(ctx.output/"Progress.json",state)


def Project(ctx, key, source, build):
    ctx.sdk()
    key=key.removeprefix("switch/")
    index=ctx.folder/"Enabled.json"
    entry=Load(index)[key]
    receipt=ctx.folder/(key+".switches.json")
    Require(sha256(ReadBytes(receipt)).hexdigest()==entry["receipt"] and Load(receipt)["rule"]==entry["rule"],
            "switch evidence changed")
    rule=entry["rule"]
    names={binding["owner"] for binding in rule["rules"].values()}
    raw=ReadBytes(source)
    fields=Decode(rule,Features(raw,names),build)
    ctx.check()
    Require(fields==Decode(rule,Features(raw,names),build) and entry==Load(index)[key], "unstable switch")
    return dict(fields=fields,rule=digest(rule),source=sha256(raw).hexdigest(),native_acceptance="not_established")


if __name__ == "__main__":
    ctx=Context(Path(sys.argv[1]))
    if len(sys.argv)==2:
        Run(ctx)
    else:
        print(json.dumps(Project(ctx,sys.argv[2],Path(sys.argv[3]),sys.argv[4]),allow_nan=False))
