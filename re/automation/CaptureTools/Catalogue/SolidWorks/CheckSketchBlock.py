# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.SolidWorks.CheckCombine import Near, Vector


def CheckSketchBlock(case, observed):
    if observed["body_count"]!=0 or observed["surface_body_count"]!=0:
        raise ValueError("sketch block unexpectedly created a body")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or "HostSketch" not in names or
            any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("sketch block feature tree differs")
    host=next(item for item in features if item["name"]=="HostSketch")
    if host["type"]!="ProfileFeature": raise ValueError("sketch block host differs")
    block=observed["block"]
    if (block["name"]!="Tab" or block["type"]!="SketchBlockDef" or block["linked"] is not False
            or not Vector(block["insertion_point_mm"],[0,0,0]) or block["line_count"]!=4 or len(block["segments"])!=4):
        raise ValueError("sketch block definition differs")
    expected=[([0,0,0],[10,0,0]),([10,0,0],[10,5,0]),([10,5,0],[0,5,0]),([0,5,0],[0,0,0])]
    for first,last in expected:
        matches=[line for line in block["segments"] if line["construction"] is False and
                 ((Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                  (Vector(line["end_mm"],first) and Vector(line["start_mm"],last)))]
        if len(matches)!=1: raise ValueError("sketch block definition geometry differs")
    instances=block["instances"]; mode=case["options"]["program"]["operation"]["mode"]
    if (mode=="instances" and len(instances)!=2) or (mode=="definition" and len(instances)>1):
        raise ValueError("sketch block instance count differs")
    expected_positions=([0,20] if mode=="instances" else [0]*len(instances))
    names=[item["name"] for item in instances]
    if len(names)!=len(set(names)) or any(not isinstance(name,str) or not name for name in names):
        raise ValueError("sketch block instance identities differ")
    for x in expected_positions:
        matches=[item for item in instances if Vector(item["position_mm"],[x,0,0])]
        if len(matches)!=1: raise ValueError("sketch block placement differs")
        item=matches[0]
        if (item["definition_equality"]!=1 or item["host_equality"]!=1 or not Near(item["scale"],1) or not Near(item["angle_rad"],0)
                or len(item["segments_mm"])!=4):
            raise ValueError("sketch block instance ownership or transform differs")
        for first,last in expected:
            a=[first[0]+x,first[1],first[2]]; b=[last[0]+x,last[1],last[2]]
            found=[line for line in item["segments_mm"] if len(line)==2 and ((Vector(line[0],a) and Vector(line[1],b)) or (Vector(line[1],a) and Vector(line[0],b)))]
            if len(found)!=1: raise ValueError("sketch block transformed geometry differs")
    if observed["units_code"]!=5: raise ValueError("sketch block display units differ")
