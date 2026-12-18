# SPDX-License-Identifier: MIT
"""Compare working timeline owners to the exact native training checkpoint."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

from OperationFields import ReadBytes, Require
from Records import digest
from VerifyRules import CheckFrozen


def TrainingSources(inputs,groups,training):
    from ReplayRetained import SourceKey
    wanted={pin for pin in inputs if "archive:"+pin in training}
    found={pin:[] for pin in wanted}
    if not wanted:
        return found
    runs={}
    for group in groups.values():
        for row in group:
            run,identity,_,_=row
            key=list(SourceKey(row))
            if "source:"+digest(key) in training:
                runs.setdefault(run,{}).setdefault(identity,{})[tuple(key)]=row
    for run,cases in runs.items():
        for path in run.glob("NativeCheckpoints/*/*.json"):
            if "checkpoint:"+path.stem not in training:
                continue
            Require(path.resolve(strict=True)==path,"redirected native checkpoint")
            checkpoint=json.loads(ReadBytes(path))
            relevant=wanted.intersection(checkpoint["files"].values())
            if not relevant:
                continue
            Require(path.stem==digest(checkpoint) and checkpoint["exhausted"] is None
                    and len(checkpoint["outcomes"])==1,"invalid timeline checkpoint")
            key,outcome=next(iter(checkpoint["outcomes"].items()))
            Require(outcome is None,"failed timeline checkpoint")
            for row in cases.get("solidworks:"+key[:16],{}).values():
                for pin in relevant:
                    found[pin].append((row,path.stem))
    return found


def MeasureTyped(row,peer,feature):
    import math
    definition=row["definition"]
    native=feature["operation"]
    typed=peer.definition
    Require(row["suppressed"] is False and peer.suppressed is False,"inactive typed operation")
    Require(definition["end_condition"]["value"]=="blind","unsupported typed end condition")
    def Length(name,expected):
        field=definition[name]
        value=field["value"]
        Require(field["unit"]=="mm" and field["kind"]["value"]=="length" and
                type(value) in (int,float) and type(expected) in (int,float) and
                math.isfinite(value) and math.isfinite(expected) and
                math.isclose(value,expected*1000,rel_tol=0,abs_tol=1e-10),
                "native "+name+" differs")
        return value
    if definition["$type"]=="HoleFeature":
        data=typed.object_data
        Require(row["attributes"]["native_type"]=="Cut" and feature["type"]=="SketchHole"
                and data["native_class"]=="moSketchHole" and data["native_object_id"]==row["attributes"]["native_object_id"]
                and native["kind"]=="simple_hole" and native["type"]==0 and native["draft"] is False,
                "different native hole operation")
        return dict(depth_mm=Length("depth",native["depth_m"]),diameter_mm=Length("diameter",native["diameter_m"]))
    Require(feature["type"]==row["attributes"]["native_type"]=="Extrusion" and
            type(typed).__name__=="ExtrusionFeature" and native["kind"]=="extrude" and
            native["end1"]==0 and native["both_directions"] is False and native["thin"] is False
            and native["from_type"] in (0,3) and typed.end_condition.value=="blind"
            and typed.symmetric is definition["symmetric"] is False,
            "different native extrusion operation")
    depth=Length("length",native["depth1_m"])
    Require(typed.length.unit=="mm" and typed.length.value==depth and type(native["reverse_direction"]) is bool
            and typed.reversed is definition["reversed"] is native["reverse_direction"],"different depth or direction")
    fields=dict(depth_mm=depth,reverse_direction=typed.reversed,native_metres={"depth1_m":native["depth1_m"]})
    if native["from_type"]==3:
        Require(type(native["offset_reverse"]) is bool and native["offset_m"]>0,"invalid native offset")
        signed=Length("offset",native["offset_m"]*(-1 if native["offset_reverse"] else 1))
        Require(typed.offset.unit=="mm" and typed.offset.value==signed,"different retained offset")
        fields["native_metres"]["offset_m"]=native["offset_m"]
        fields.update(signed_offset_mm=signed,offset_reverse=native["offset_reverse"])
    else:
        Require(native["offset_m"]==0 and typed.offset is definition["offset"] is None,"unexpected offset")
    return fields


def MeasureMidplane(row,feature,raw,pin):
    from BossMidplaneDepth import Extract
    attrs=row["attributes"]
    pair=attrs["solidworks.research_midplane_extent"]
    native=feature["operation"]
    fields=Extract(raw,attrs["native_object_id"])
    Require(pair["source"]==pin and pair["status"]=="provisional" and pair["publication"] is False
            and pair["fields"]==fields and fields["profile_id"]==attrs["profile_native_id"]
            and fields["owner_name"]==row["name"] and not row["suppressed"],
            "working and frozen midplane owners differ")
    Require(feature["type"]==attrs["native_type"]=="Extrusion" and native["kind"]=="extrude"
            and native["both_directions"] is False and native["thin"] is False
            and native["end1"]==6 and native["from_type"]==0 and native["offset_m"]==0
            and fields["reverse_direction"] is native["reverse_direction"]
            and type(native["depth1_m"]) in (float,int)
            and native["depth1_m"]==fields["total_depth"]["metres"],"different native midplane state")
    return dict(native_metres={"depth1_m":native["depth1_m"]},axial_interval_mm=fields["axial_interval_mm"])


def MeasureThin(row,feature,raw,pin):
    from ThinBossWallExtent import Extract
    attrs=row["attributes"]
    pair=attrs["solidworks.research_thin_extent"]
    native=feature["operation"]
    fields=Extract(raw,attrs["native_object_id"])
    Require(pair["source"]==pin and pair["status"]=="provisional" and pair["publication"] is False
            and pair["fields"]==fields and fields["profile_id"]==attrs["profile_native_id"]
            and attrs["length_mm"]==fields["axial_depth"]["millimetres"] and not row["suppressed"],
            "working and frozen thin owners differ")
    Require(feature["type"]=="ExtruThin" and attrs["native_type"]=="Extrusion" and native["kind"]=="extrude"
            and native["both_directions"] is False and native["thin"] is True
            and native["end1"]==native["from_type"]==0 and native["offset_m"]==0
            and native["thin_type"]==fields["wall_mode"]
            and fields["axial_reverse"] is native["reverse_direction"],"different native thin state")
    lengths={}
    for name,key in (("axial_depth","depth1_m"),("first_wall","thickness1_m"),("second_wall","thickness2_m")):
        Require(type(native[key]) in (int,float) and fields[name]["metres"]==native[key],"different native "+name)
        lengths[key]=native[key]
    return dict(native_metres=lengths,reverse_direction=native["reverse_direction"],
                wall_mode=fields["wall_mode"],secondary_wall_activity="unestablished")


def MeasurePair(row,feature,raw,pin):
    from BossTwoDirectionDepth import Extract
    attrs=row["attributes"]
    pair=attrs["solidworks.research_two_direction"]
    native=feature["operation"]
    fields=Extract(raw,attrs["native_object_id"])
    Require(pair["source"]==pin and pair["status"]=="provisional" and pair["publication"] is False
            and pair["fields"]==fields and fields["owner_name"]==row["name"]
            and fields["profile_id"]==attrs["profile_native_id"] and not row["suppressed"],
            "working and frozen two-direction owners differ")
    Require(feature["type"]==attrs["native_type"]=="Extrusion" and native["kind"]=="extrude"
            and native["both_directions"] is True and native["thin"] is False
            and native["end1"]==native["end2"]==native["from_type"]==0 and native["offset_m"]==0
            and fields["direction"]["reverse_direction"] is native["reverse_direction"],
            "different native two-direction state")
    lengths={}
    for side,key in (("first","depth1_m"),("second","depth2_m")):
        Require(type(native[key]) in (int,float) and fields[side]["metres"]==native[key],
                "different native "+side+" depth")
        lengths[key]=native[key]
    return dict(native_metres=lengths,reverse_direction=native["reverse_direction"])


def Compare(pin,binding,spec,record,rows,db,training):
    from SketchLengthTransfer import Preflight
    from SketchOnlyEvidence import TimelineCase
    Require(len(rows)==1,"no unique exclusively training-owned checkpoint")
    row,checkpoint=rows[0]
    case=Preflight(db,row,TimelineCase,training=training)
    sample,=[s for s in case["samples"] if s["source"]==pin and s["checkpoint"]==checkpoint]
    target=Path(binding["document"])
    data=ReadBytes(target)
    Require(sha256(data).hexdigest()==binding["document_sha256"],"working timeline changed")
    document=json.loads(data)
    Require(document["source"]["sha256"]==pin and binding["revision"]==spec["working_reader"]["revision"],
            "working timeline source or revision mismatch")
    path=Path(binding["path"])
    Require(ReadBytes(path)==sample["raw"],"working archive differs from native checkpoint")
    Require(sample["source"]==pin and sample["build"]==spec["build"],"checkpoint or build mismatch")
    from convert import open_document
    retained=open_document(sample["raw"],source_format="solidworks.sldprt",strict=True,
                           include_brep=False,include_tessellation=False)
    working=document["feature_timeline"]["$tuple"]
    measured=sample["native"]["feature_tree"]
    owners={step.id:step for step in retained.feature_timeline}
    Require(len(owners)==len(retained.feature_timeline),"duplicate retained owner")
    names=Counter(row["name"] for row in working)
    ids=Counter(row["id"] for row in working)
    native_names=Counter(row["name"] for row in measured)
    unique={f["name"]:f for f in measured if native_names[f["name"]]==1}
    typed_checks={}
    matches={}
    held={}
    for row in working:
        key,name=row["id"],row["name"]
        attrs=row["attributes"]
        peer=owners.get(key)
        feature=unique.get(name)
        object_id=attrs.get("native_object_id")
        if (not name or names[name]!=1 or ids[key]!=1 or not feature or not feature["type"]
                or not peer or peer.name!=name or type(object_id)!=int or key!="sldprt:feature:"+str(object_id)
                or peer.attributes.get("native_object_id")!=object_id
                or peer.attributes.get("native_type")!=attrs.get("native_type")):
            held[key]="no unique cross-reader owner and native name"
            continue
        if any(feature[k] for k in ("suppressed","error_code","warning")):
            held[key]="native feature inactive or unhealthy"
            continue
        measures=[measure for key,measure in (("solidworks.research_two_direction",MeasurePair),
                  ("solidworks.research_thin_extent",MeasureThin),("solidworks.research_midplane_extent",MeasureMidplane))
                  if key in attrs]
        if measures:
            try:
                measure,=measures
                fields=measure(row,feature,sample["raw"],pin)
                typed_checks[key]=dict(status="training_replay_match",fields=fields,publication=False)
            except (TypeError,KeyError,AttributeError,ValueError,OverflowError,ImportError,RuntimeError) as exc:
                typed_checks[key]=dict(status="held",reason=str(exc)[:180],publication=False)
        elif (row["definition"] or {}).get("$type") in ("HoleFeature","ExtrusionFeature"):
            try:
                fields=MeasureTyped(row,peer,feature)
                typed_checks[key]=dict(status="training_replay_match",fields=fields,publication=False)
            except (TypeError,KeyError,AttributeError,ValueError,OverflowError) as exc:
                typed_checks[key]=dict(status="held",reason=str(exc)[:180],publication=False)
        native=(row["definition"] or {}).get("object_data",{})
        cls=native.get("native_class")
        if not cls or native.get("native_object_id")!=object_id or getattr(peer.definition,"object_data",{}).get("native_class")!=cls:
            held[key]="no matching archive class"
            continue
        matches[key]=dict(name=name,object_id=object_id,archive_class=cls,
                          reader_type=attrs["native_type"],measured_type=feature["type"])
    CheckFrozen(record)
    Require(ReadBytes(path)==sample["raw"] and ReadBytes(target)==data,"working source changed")
    return dict(status="measured_subset" if matches else "held",source=pin,document=binding["document_sha256"],
                checkpoint=sample["checkpoint"],build=sample["build"],native=digest(sample["native"]),
                baseline=spec["baseline"],recipe=case["case"]["recipe"],training_case=case["source"],matches=matches,holds=held,typed_checks=typed_checks,
                unmatched_native=[f["name"] for f in measured if f["name"] not in {m["name"] for m in matches.values()}],
                registry_admission=False,native_acceptance="not_established")


def Align(inputs,spec,db,record,groups,training):
    if not inputs:
        return {}
    sys.path.insert(0,str(Path(record["reader"])/"src"))
    sources=TrainingSources(inputs,groups,training)
    results={}
    for pin,binding in inputs.items():
        try:
            results[pin]=Compare(pin,binding,spec,record,sources.get(pin,[]),db,training)
        except (ValueError,TypeError,KeyError,OSError,RuntimeError,ImportError,sqlite3.Error) as exc:
            results[pin]=dict(status="held",reason=str(exc)[:240],registry_admission=False)
    return results
