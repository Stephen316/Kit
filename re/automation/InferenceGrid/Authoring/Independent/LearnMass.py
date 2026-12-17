# SPDX-License-Identifier: MIT
"""Infer SI cache columns by comparing disjoint geometric edits to native reopens."""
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


def LearnMass(groups,targets,build,baseline):
    excluded={"archive:"+p for p in targets}
    for target in targets.values():
        excluded.add("resolved:"+target["resolved"])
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
    proof=dict(rule=rule,sha256=digest(rule),training=[digest(c["tokens"]) for c in training],
               training_saves=len(rows),validation=[])
    for case in validation:
        checks=list(Examples(case,build))
        Require(all(Agrees(values[index],truth[field]) for values,truth in checks
                    for field,index in columns.items()),"mass validation failed")
        proof["validation"].append(dict(tokens=digest(case["tokens"]),saves=len(checks),
                                        checkpoint=case["samples"][0]["checkpoint"]))
    return proof


def ApplyMass(proof,targets):
    fields=proof["rule"]["columns"]
    return {pin:dict(rule=proof["sha256"],fields={k:float(info["mass_record"][i]) for k,i in fields.items()},
                     status="cache_projection",unassigned=sorted(set(range(14))-set(fields.values())),
                     native_acceptance="not_established") for pin,info in targets.items()}
