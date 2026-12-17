# SPDX-License-Identifier: MIT
"""Infer SI cache columns by comparing disjoint geometric edits to native reopens."""
import json
from ReplayRetained import ReadBytes
from math import isclose,isfinite
from CaseEvidence import CaseEvidence
from OperationFields import Require
from Records import digest
from WorkingProperties import Information


def Examples(case,build):
    from convert.adapters.solidworks import SldprtArchive
    for sample in case["samples"]:
        Require(sample["build"]==build,"different mass control build")
        info=Information(SldprtArchive.from_bytes(sample["raw"]))
        native=sample["native"]
        Require(native["configuration"]==info["configuration"] and native["body_count"]==1,
                "different native mass scope")
        coords=native["center_of_mass_mm"]
        Require(len(coords)==3 and native["volume_mm3"]>0,"invalid native mass reading")
        yield list(map(float,info["mass_record"])),dict(volume_m3=native["volume_mm3"]/1e9,
            **{"center_"+k+"_m":v/1000 for k,v in zip("xyz",coords,strict=True)})


def Agrees(value,expected):
    return isfinite(value) and isfinite(expected) and isclose(value,expected,rel_tol=1e-12,abs_tol=5.1e-17)


def SourceCases(groups,targets):
    roster={}
    for group in groups.values():
        for row in group:
            roster.setdefault(row[0],{})[row[1]]=row
    matched={}
    for run,cases in roster.items():
        for path in run.glob("NativeCheckpoints/*/*.json"):
            checkpoint=json.loads(ReadBytes(path))
            pins=targets.keys() & set(checkpoint["files"].values())
            if not pins:
                continue
            Require(path.stem==digest(checkpoint) and checkpoint["exhausted"] is None
                    and len(checkpoint["outcomes"])==1,"invalid mass source checkpoint")
            key,outcome=next(iter(checkpoint["outcomes"].items()))
            row=cases.get("solidworks:"+key[:16])
            if row is None:
                continue
            Require(outcome is None and matched.keys().isdisjoint(pins),"ambiguous mass input")
            case=CaseEvidence(row)
            for pin in pins:
                sample,=[t for t in case["samples"] if t["source"]==pin and t["checkpoint"]==path.stem]
                matched[pin]=(case["tokens"],sample)
    return matched


def LearnMass(groups,targets,build,baseline,matched):
    excluded={"archive:"+p for p in targets}
    for target in targets.values():
        excluded.add("resolved:"+target["resolved"])
    for tokens,_ in matched.values():
        excluded.update(tokens)
    training,validation=[],[]
    for recipe in ("revolve-two-direction","revolve-midplane"):
        chosen=[]
        for group in groups.values():
            for row in group:
                if row[2]["case"]["recipe"]!=recipe:
                    continue
                case=CaseEvidence(row)
                if not excluded.isdisjoint(case["tokens"]):
                    continue
                chosen.append(case)
                excluded.update(case["tokens"])
                if len(chosen)==4:
                    break
            if len(chosen)==4:
                break
        Require(len(chosen)==4,"not enough independent mass controls")
        training.extend(chosen[:3])
        validation.append(chosen[3])
    rows=[row for case in training for row in Examples(case,build)]
    columns={}
    for field in sorted(rows[0][1]):
        Require(len({truth[field] for _,truth in rows})>=3,"insufficient variation for "+field)
        matches=[i for i in range(14) if all(Agrees(values[i],truth[field]) for values,truth in rows)]
        Require(len(matches)==1,"unresolved mass column "+field)
        columns[field]=matches[0]
    Require(len(set(columns.values()))==4,"ambiguous mass binding")
    rule=dict(columns=columns,build=build,member="docProps/ISolidWorksInformation.xml",
              property="SW-MassProp-Config-0",baseline=baseline)
    proof=dict(rule=rule,sha256=digest(rule),controls=[c["source"] for c in training+validation],training=[digest(c["tokens"]) for c in training],
               training_saves=len(rows),validation=[])
    for case in validation:
        checks=list(Examples(case,build))
        Require(all(Agrees(values[index],truth[field]) for values,truth in checks
                    for field,index in columns.items()),"mass validation failed")
        proof["validation"].append(dict(tokens=digest(case["tokens"]),saves=len(checks),
                                        checkpoint=case["samples"][0]["checkpoint"]))
    return proof


def ApplyMass(proof,targets,matched):
    fields=proof["rule"]["columns"]
    results={}
    for pin,info in targets.items():
        projection={k:float(info["mass_record"][i]) for k,i in fields.items()}
        result=results[pin]=dict(rule=proof["sha256"],fields=projection,status="cache_projection",
            unassigned=sorted(set(range(14))-set(fields.values())),native_acceptance="not_established")
        if pin not in matched:
            continue
        _,sample=matched[pin]
        native=sample["native"]
        result.update(native=digest(native),checkpoint=sample["checkpoint"],build=sample["build"])
        if (sample["build"]!=proof["rule"]["build"] or native["configuration"]!=info["configuration"]
                or native["body_count"]!=1):
            result.update(status="held",reason="native mass scope differs")
            continue
        truth=dict(volume_m3=native["volume_mm3"]/1e9,
            **{"center_"+k+"_m":v/1000 for k,v in zip("xyz",native["center_of_mass_mm"],strict=True)})
        result["status"]="native_field_match" if all(Agrees(projection[k],v) for k,v in truth.items()) else "native_field_conflict"
    return results
