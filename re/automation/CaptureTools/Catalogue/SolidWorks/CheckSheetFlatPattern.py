# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import PlaneNormal, CheckBody, Near, Vector


def CheckSheetFlatPattern(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("flat pattern developed solid differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"RecipeProfile","RecipeFeature","EdgeFlangeFeature","FlatPatternFeature"}<=set(names)
            or any(f["suppressed"] is not False or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("flat pattern feature tree differs")
    base=next(f for f in features if f["name"]=="RecipeFeature"); edge=next(f for f in features if f["name"]=="EdgeFlangeFeature"); flat=next(f for f in features if f["name"]=="FlatPatternFeature")
    if (base["type"]!="SMBaseFlange" or "RecipeProfile" not in base["parents"] or edge["type"]!="EdgeFlange"
            or "RecipeFeature" not in edge["parents"] or flat["type"]!="FlatPattern" or not {"RecipeFeature","EdgeFlangeFeature"}.intersection(flat["parents"])
            or sum(f["type"]=="SheetMetal" for f in features)!=1):
        raise ValueError("flat pattern feature ownership differs")
    profile=observed["profile"]; entities=profile["entities"]
    edges=[([0,0,0],[40,0,0]),([40,0,0],[40,20,0]),([40,20,0],[0,20,0]),([0,20,0],[0,0,0])]
    if profile["fully_defined"] is not True or len(entities)!=4: raise ValueError("sheet seed profile differs")
    for first,last in edges:
        matches=[e for e in entities if e["kind"]=="line" and e["construction"] is False and
                 ((Vector(e["start_mm"],first) and Vector(e["end_mm"],last)) or
                  (Vector(e["start_mm"],last) and Vector(e["end_mm"],first)))]
        if len(matches)!=1: raise ValueError("sheet seed outline differs")
    sheet=observed["sheet"]
    if (sheet["is_sheet_metal"] is not True or sheet["cylindrical_face_count"]!=0 or sheet["allowance_type"]!=2
            or not Near(sheet["base_thickness_m"]*1000,1) or not Near(sheet["sheet_thickness_m"]*1000,1)
            or not Near(sheet["bend_radius_m"]*1000,1) or not Near(sheet["k_factor"],.5)
            or sheet["auto_relief"] is not True or sheet["relief_type"]!=1):
        raise ValueError("flat pattern sheet parameters differ")
    flange=observed["edge_flange"]
    if (type(flange.get("offset_type")) is not int or flange["offset_type"]!=1
            or not Near(flange["angle_rad"],pi/2) or not Near(flange["length_m"],.010) or flange["length_type"]!=1 or flange["position_type"]!=1
            or flange["default_radius"] is not True or not Near(flange["radius_m"],.001)
            or flange["default_allowance"] is not True or flange["default_relief"] is not True or flange["edge_count"]!=1 or len(flange["edges"])!=1):
        raise ValueError("flat pattern source flange settings differ")
    source=flange["edges"][0]; ends=source["endpoints_mm"]
    if (source["body_equality"]!=1 or len(ends)!=2 or not ((Vector(ends[0],[0,20,1]) and Vector(ends[1],[40,20,1]))
            or (Vector(ends[1],[0,20,1]) and Vector(ends[0],[40,20,1])))):
        raise ValueError("flat pattern source edge differs")
    outline=observed["flat_outline"]; length=26+3*pi/4
    outline_edges=[([0,0,1],[40,0,1]),([40,0,1],[40,length,1]),([40,length,1],[0,length,1]),([0,length,1],[0,0,1])]
    if not Near(outline["area_mm2"],40*length) or len(outline["edges"])!=4: raise ValueError("flat outline area or edge count differs")
    for first,last in outline_edges:
        matches=[e for e in outline["edges"] if len(e)==2 and ((Vector(e[0],first) and Vector(e[1],last)) or (Vector(e[1],first) and Vector(e[0],last)))]
        if len(matches)!=1: raise ValueError("flat outline geometry differs")
    flat_data=observed["flat_pattern"]; face=flat_data["fixed_face"]; plane=face["plane_params_m"]
    if (face["owner_equality"]!=1 or not Vector(face["normal"],[0,0,-1]) or not Near(face["area_mm2"],720)
            or not isinstance(plane,list) or len(plane)!=6 or not PlaneNormal(plane[:3],[0,0,-1]) or not Near(plane[5],0)):
        raise ValueError("flat pattern fixed face differs")
    lines=flat_data["bend_lines"]; y=18+3*pi/8
    if len(lines)!=1 or lines[0]["kind"]!="line" or not Near(lines[0]["length_mm"],40):
        raise ValueError("flat pattern bend line roster differs")
    if case["recipe"]=="sm-bend-lines" and lines[0].get("sketch_visibility")!=2:
        raise ValueError("flat pattern bend-line sketch is not visible")
    start,end=lines[0]["start_mm"],lines[0]["end_mm"]
    if not ((Vector(start,[0,y,0]) and Vector(end,[40,y,0])) or (Vector(end,[0,y,0]) and Vector(start,[40,y,0]))
            or (Vector(start,[0,y,1]) and Vector(end,[40,y,1])) or (Vector(end,[0,y,1]) and Vector(start,[40,y,1]))):
        raise ValueError("flat pattern bend line geometry differs")
    if observed["units_code"]!=5: raise ValueError("sheet display units differ")
