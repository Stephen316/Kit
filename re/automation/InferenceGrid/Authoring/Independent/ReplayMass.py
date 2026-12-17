# SPDX-License-Identifier: MIT
"""Reload the source-bound property rule and recheck its native controls."""
import json
from hashlib import sha256
from pathlib import Path
from CaseEvidence import CaseEvidence, ControlTokens, Observe
from LearnMass import Agrees, Examples, LearnMass, SourceCases, ApplyMass
from OperationFields import Examples as NativeExamples, Require
from ProgressCapture import Read
from ReplayRetained import SourceKey, ReadBytes
from Records import digest
from SelectComparisons import Resolve


def Replay(proof,groups,build,baseline):
    rule=proof["rule"]
    columns=rule["columns"]
    Require(digest(rule)==proof["sha256"] and rule["build"]==build and rule["baseline"]==baseline
            and rule["property"]=="SW-MassProp-Config-0" and rule["member"]=="docProps/ISolidWorksInformation.xml"
            and set(columns)=={"center_x_m","center_y_m","center_z_m","volume_m3"}
            and len(set(columns.values()))==4 and all(type(v) is int and 0<=v<14 for v in columns.values()),
            "invalid saved property rule")
    roster={tuple(SourceKey(r)):r for group in groups.values() for r in group}
    Require(len(proof["controls"])==8 and len(proof["training"])==6 and len(proof["validation"])==2,
            "incomplete mass proof")
    used=set()
    count=0
    for i,source in enumerate(proof["controls"]):
        case=CaseEvidence(roster[tuple(source)])
        recipe=("revolve-two-direction","revolve-midplane")[i//3 if i<6 else i-6]
        Require(case["case"]["recipe"]==recipe and used.isdisjoint(case["tokens"]),"mass control overlap")
        used.update(case["tokens"])
        checks=list(Examples(case,build))
        pin=digest(case["tokens"])
        if i<6:
            Require(proof["training"][i]==pin,"mass training evidence changed")
            count+=len(checks)
        else:
            Require(proof["validation"][i-6]==dict(tokens=pin,saves=len(checks),
                checkpoint=case["samples"][0]["checkpoint"]),"mass validation evidence changed")
        Require(all(Agrees(values[index],truth[field]) for values,truth in checks
                    for field,index in columns.items()),"saved mass binding no longer matches")
    Require(count==proof["training_saves"],"mass roster changed")


def CaptureSources(spec,snapshot,targets,matched):
    profile=spec.get("midplane_owner") or spec.get("radius_owner")
    if not profile:
        return []
    wanted=set(targets)-matched.keys()
    if not wanted:
        return []
    config=Path(profile["config"])
    settings=Read(config,profile["sha256"])
    receipts=[]
    hits={}
    for path in sorted((config.parent/"ProgressCapture").glob("*.json")):
        try:
            claim=Read(path)
            if "folder" not in claim:
                continue
            evidence=Resolve(path,claim,profile,snapshot,settings,wanted)
            if not evidence:
                continue
            report=Read(Path(evidence["report"]),evidence["sha256"])
            data={a["file"]:ReadBytes(Path(a["path"])) for a in report["archives"]}
            samples=NativeExamples(report["measurements"],data,digest(report),observer=Observe)
            tokens=ControlTokens(report["case"])|{"archive:"+s["source"] for s in samples}
            receipts.append(evidence)
            for sample in samples:
                if sample["source"] in wanted:
                    hits.setdefault(sample["source"],[]).append((sorted(tokens),sample))
        except (ValueError,TypeError,KeyError,OSError) as exc:
            receipts.append(dict(claim=path.name,held=str(exc)[:240]))
    for pin,records in hits.items():
        if len(records)==1:
            matched[pin]=records[0]
    return receipts


def RunMass(groups,targets,spec,revision,snapshot):
    build,baseline=spec["build"],spec["baseline"]
    matched=SourceCases(groups,targets)
    reports=CaptureSources(spec,snapshot,targets,matched)
    here=Path(__file__).parent
    scope=digest([baseline,build,snapshot,*[sha256(ReadBytes(here/name)).hexdigest() for name in
                  ("LearnMass.py","WorkingProperties.py","ReplayMass.py","CaseEvidence.py")]])
    root=Path(spec["mass_rules"])
    path=root/(scope+".json")
    if path.exists():
        record=Read(path)
        proof=Read(root/(record["publication"]+".json"))
        Require(proof["scope"]==scope and proof["snapshot"]==snapshot and
                sha256(json.dumps(proof,sort_keys=True).encode()).hexdigest()==record["publication"],
                "changed mass rule publication")
        Replay(proof,groups,build,baseline)
        mode="reloaded"
    else:
        proof=dict(LearnMass(groups,targets,build,baseline,matched),revision=revision,snapshot=snapshot,scope=scope)
        mode="learned"
    results=ApplyMass(proof,targets,matched)
    for pin,(tokens,_) in matched.items():
        key=digest(tokens)
        results[pin]["exposure"]=("training_replay" if key in proof["training"] else
            "validation_replay" if any(v["tokens"]==key for v in proof["validation"]) else "source_comparison")
    return dict(proof=proof,learning=mode,results=results,reports=reports)
