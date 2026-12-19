# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckConvertFaceEdges(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("converted sketch seed solid differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","ConvertedSketch"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("converted sketch feature tree differs")
    owner=next(item for item in features if item["name"]=="ConvertedSketch")
    if owner["type"]!="ProfileFeature" or "SeedFeature" not in owner["parents"]:
        raise ValueError("converted sketch support parent differs")
    sketch=observed["converted_sketch"]; support=sketch["support"]; plane=support["plane_params_m"]
    if (sketch["fully_defined"] is not True or sketch["is_3d"] is not False
            or any(not dimension["name"].startswith("KitFinalize_") for dimension in sketch["dimensions"])
            or support["owner_equality"]!=1 or not Vector(support["normal"],[0,0,1]) or not Near(support["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not Vector(plane[:3],[0,0,1]) or not Near(plane[5]*1000,10)):
        raise ValueError("converted sketch support or constraint state differs")
    expected_edges=[([0,0,10],[40,0,10]),([40,0,10],[40,20,10]),([40,20,10],[0,20,10]),([0,20,10],[0,0,10])]
    lines=sketch["entities"]; relations=sketch["relations"]
    if len(lines)!=4 or any(line["kind"]!="line" or line["construction"] is not False for line in lines):
        raise ValueError("converted sketch must contain four lines")
    if any(relation["suppressed"] is not False for relation in relations): raise ValueError("suppressed sketch relation")
    seen=set()
    for first,last in expected_edges:
        matches=[line for line in lines if (Vector(line["start_mm"],first) and Vector(line["end_mm"],last)) or
                 (Vector(line["end_mm"],first) and Vector(line["start_mm"],last))]
        if len(matches)!=1: raise ValueError("converted line geometry differs")
        line=matches[0]; identity=tuple(line["id"])
        if identity in seen: raise ValueError("converted line identity repeated")
        seen.add(identity)
        links=[rel for rel in relations if rel["type"]==32 and any(segment==line["id"] for segment in rel["segment_ids"])]
        if len(links)!=1 or len(links[0]["source_edges"])!=1: raise ValueError("converted line lacks a unique use-edge relation")
        source=links[0]["source_edges"][0]; ends=source["endpoints_mm"]; equalities=source["seed_equalities"]
        if (source["body_equality"]!=1 or len(equalities)!=4 or sum(value==1 for value in equalities)!=1 or len(ends)!=2
                or not ((Vector(ends[0],first) and Vector(ends[1],last)) or (Vector(ends[1],first) and Vector(ends[0],last)))):
            raise ValueError("converted line does not own its exact seed edge")
    if observed["units_code"]!=5: raise ValueError("converted sketch display units differ")
