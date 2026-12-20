# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, FlatPatternMember, Near, Vector


def CheckSheetEdgeFlange(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("edge flange solid geometry differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"RecipeProfile","RecipeFeature","EdgeFlangeFeature"}<=set(names)
            or any((f["suppressed"] is not False and not FlatPatternMember(f, features)) or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("edge flange feature tree differs")
    base=next(f for f in features if f["name"]=="RecipeFeature"); owner=next(f for f in features if f["name"]=="EdgeFlangeFeature")
    if (base["type"]!="SMBaseFlange" or "RecipeProfile" not in base["parents"] or owner["type"]!="EdgeFlange"
            or "RecipeFeature" not in owner["parents"] or sum(f["type"]=="SheetMetal" for f in features)!=1):
        raise ValueError("edge flange feature ownership differs")
    profile=observed["profile"]; entities=profile["entities"]
    edges=[([0,0,0],[40,0,0]),([40,0,0],[40,20,0]),([40,20,0],[0,20,0]),([0,20,0],[0,0,0])]
    if profile["fully_defined"] is not True or len(entities)!=4: raise ValueError("sheet seed profile differs")
    for first,last in edges:
        matches=[e for e in entities if e["kind"]=="line" and e["construction"] is False and
                 ((Vector(e["start_mm"],first) and Vector(e["end_mm"],last)) or
                  (Vector(e["start_mm"],last) and Vector(e["end_mm"],first)))]
        if len(matches)!=1: raise ValueError("sheet seed outline differs")
    sheet=observed["sheet"]
    if (sheet["is_sheet_metal"] is not True or sheet["cylindrical_face_count"]!=2 or sheet["allowance_type"]!=2
            or not Near(sheet["base_thickness_m"]*1000,1) or not Near(sheet["sheet_thickness_m"]*1000,1)
            or not Near(sheet["bend_radius_m"]*1000,1) or not Near(sheet["k_factor"],.5)
            or sheet["auto_relief"] is not True or sheet["relief_type"]!=1):
        raise ValueError("edge flange sheet parameters differ")
    flange=observed["edge_flange"]
    if (type(flange.get("offset_type")) is not int or flange["offset_type"]!=1
            or not Near(flange["angle_rad"],pi/2) or not Near(flange["length_m"],.010) or flange["length_type"]!=1 or flange["position_type"]!=1
            or flange["default_radius"] is not True or not Near(flange["radius_m"],.001)
            or flange["default_allowance"] is not True or flange["default_relief"] is not True
            or flange["edge_count"]!=1 or len(flange["edges"])!=1):
        raise ValueError("edge flange native settings differ")
    edge=flange["edges"][0]; ends=edge["endpoints_mm"]
    if (edge["body_equality"]!=1 or len(ends)!=2 or not ((Vector(ends[0],[0,20,1]) and Vector(ends[1],[40,20,1]))
            or (Vector(ends[1],[0,20,1]) and Vector(ends[0],[40,20,1])))):
        raise ValueError("edge flange source edge differs")
    cylinders=flange["cylinders"]
    if len(cylinders)!=2: raise ValueError("edge flange bend cylinder roster differs")
    for radius in (1,2):
        found=[c for c in cylinders if Near(c["radius_mm"],radius) and Near(c["area_mm2"],20*pi*radius)
               and len(c["axis_point_mm"])==3 and Near(c["axis_point_mm"][1],18) and Near(c["axis_point_mm"][2],2)
               and len(c["axis_direction"])==3 and Near(abs(c["axis_direction"][0]),1)
               and Near(c["axis_direction"][1],0) and Near(c["axis_direction"][2],0)]
        if len(found)!=1: raise ValueError("edge flange bend radius, area or axis differs")
    if observed["units_code"]!=5: raise ValueError("sheet display units differ")
