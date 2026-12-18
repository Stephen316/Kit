# SPDX-License-Identifier: MIT
"""Bind a complete set of source-owned simple-hole dimensions to the timeline."""
from dataclasses import replace
from math import isfinite


KEY="solidworks.research_simple_hole"


def Require(valid,reason):
    if not valid:
        raise ValueError(reason)


def Feature(source,step,ending,diameter,support):
    owner=step.attributes["native_object_id"]
    profile=step.attributes["profile_native_id"]
    Require(step.sketch_id and not step.suppressed and KEY not in step.attributes,
            "unsupported or previously annotated hole")
    for item in (ending,diameter):
        Require(item.get("status")=="provisional" and item["source"]==source
                and item["owner_id"]==owner and item["fields"]["owner_id"]==owner
                and item["fields"]["profile_id"]==profile and item.get("publication") is False
                and item["native_acceptance"]=="not_established",item.get("reason","hole field owner differs"))
    end=ending["fields"];size=diameter["fields"]
    Require(size["owner"]==step.id and size["profile"]==step.sketch_id and end["owner_name"]==step.name,
            "hole feature identity differs")
    mode=end["termination"]
    Require(mode in ("blind","through_all") and mode==ending["termination"]
            and end["termination_code"]==int(mode=="through_all"),"hole end mode differs")
    value=size["diameter_mm"]
    Require(isfinite(value) and value>0 and diameter["diameter_mm"]==value,"invalid stored diameter")
    depth=end["depth_mm"]
    if mode=="blind":
        Require(isfinite(depth) and depth>0 and depth==ending["depth_mm"] and end["depth_provenance"],
                "missing blind parameter")
    else:
        Require(depth is None and ending["depth_mm"] is None and end["depth_provenance"] is None,
                "unexpected through-all depth")
    fields=dict(status="source_only",source=source,owner=step.id,sketch=step.sketch_id,
                diameter_mm=value,termination=mode,depth_mm=depth,publication=False,
                native_acceptance="not_established",provenance=dict(diameter=size["provenance"],
                graph_root=end["graph_root"],termination=end["provenance"],depth=end["depth_provenance"]))
    if support.get("status")=="typed_support_candidate":
        Require(support["source"]==source and support["hole"]==step.id and support["sketch"]==step.sketch_id
                and support["publication"] is False,"hole support owner differs")
        fields["support"]=support
    else:
        fields["support"]=dict(status="held",reason=support.get("reason","no support reference"))
    return fields


def Placement(fields,item,step):
    Require(item.get("status")=="provisional",item.get("reason","no saved placement"))
    pose=item["fields"];proof=pose["provenance"]
    Require(item["source"]==fields["source"] and item["publication"] is False
            and item["native_acceptance"]=="not_established"
            and pose["owner_id"]==item["owner_id"]==step.attributes["native_object_id"]
            and pose["profile_id"]==step.attributes["profile_native_id"]
            and pose["owner"]==step.id and pose["profile"]==step.sketch_id
            and proof["support_reference"]==fields["support"]["native_reference"]
            and proof["circle"]["member_id"]==fields["provenance"]["diameter"]["circle_id"]
            and proof["forward_end"]["record_offset"]==fields["provenance"]["termination"]["record_offset"],
            "placement does not belong to this hole")
    return dict(pose,status="source_only")


def Attach(doc,ends,diameters,supports,placements):
    from interchange.Core.Common import FreezeMapping
    steps=[];outcomes={}
    for step in doc.feature_timeline:
        if step.id in ends:
            try:
                fields=Feature(doc.source.sha256,step,ends[step.id],diameters[step.id],supports[step.id])
                placement=placements[step.id]
                try:
                    fields["placement"]=Placement(fields,placement,step)
                except (TypeError,KeyError,ValueError,OverflowError) as exc:
                    fields["placement"]=dict(status="held",reason=str(exc)[:240])
                step=replace(step,attributes=FreezeMapping({**step.attributes,KEY:fields}))
                outcomes[step.id]=dict(status="source_only",attribute=KEY)
            except (TypeError,KeyError,ValueError,OverflowError) as exc:
                outcomes[step.id]=dict(status="held",reason=str(exc)[:240])
        steps.append(step)
    return replace(doc,feature_timeline=tuple(steps)),outcomes
