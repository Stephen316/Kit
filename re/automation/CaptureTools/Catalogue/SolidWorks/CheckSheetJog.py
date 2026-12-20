# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import PlaneNormal, CheckBody, FlatPatternMember, Near, Vector


def CheckSheetJog(case, observed):
    expected=ExpectedRecipe(case); thickness=1; changed=False
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("sheet base solid differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"RecipeProfile","RecipeFeature"}<=set(names)
            or any((f["suppressed"] is not False and not FlatPatternMember(f, features)) or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("sheet base feature tree differs")
    owner=next(f for f in features if f["name"]=="RecipeFeature")
    if (owner["type"]!="SMBaseFlange" or "RecipeProfile" not in owner["parents"]
            or sum(f["type"]=="SheetMetal" for f in features)!=1
            or any(f["type"] in {"EdgeFlange","SMMiteredFlange","Hem","LoftedBend"} for f in features)):
        raise ValueError("sheet base owner, parameters or bend roster differs")
    profile=observed["profile"]; entities=profile["entities"]
    edges=[([0,0,0],[40,0,0]),([40,0,0],[40,20,0]),([40,20,0],[0,20,0]),([0,20,0],[0,0,0])]
    if profile["fully_defined"] is not True or len(entities)!=4:
        raise ValueError("sheet base profile is not fully defined")
    for first,last in edges:
        matches=[e for e in entities if e["kind"]=="line" and e["construction"] is False and
                 ((Vector(e["start_mm"],first) and Vector(e["end_mm"],last)) or
                  (Vector(e["start_mm"],last) and Vector(e["end_mm"],first)))]
        if len(matches)!=1: raise ValueError("sheet base profile geometry differs")
    sheet=observed["sheet"]
    if changed and ("RecipeSheetParameters" not in names or sheet["parameter_owner"]!="RecipeSheetParameters"
                    or sheet["auto_relief"] is not True or sheet["relief_type"]!=1):
        raise ValueError("modified sheet parameter owner differs")
    if (sheet["is_sheet_metal"] is not True or sheet["cylindrical_face_count"]!=4 or sheet["allowance_type"]!=2
            or not Near(sheet["base_thickness_m"]*1000,thickness) or not Near(sheet["sheet_thickness_m"]*1000,thickness)
            or not Near(sheet["bend_radius_m"]*1000,2 if changed else 1) or not Near(sheet["k_factor"],.4 if changed else .5)):
        raise ValueError("sheet thickness, radius, allowance or bend geometry differs")
    if observed["units_code"]!=5: raise ValueError("sheet base display units differ")

    from math import pi
    owner=next((f for f in features if f["name"]=="JogFeature"),None)
    if owner is None or owner["type"]!="Jog" or not {"RecipeFeature","BendProfile"}<=set(owner["parents"]):
        raise ValueError("sketched bend feature or parents differ")
    sketch=observed["bend_profile"]; lines=sketch["entities"]
    if sketch["fully_defined"] is not True or len(lines)!=1 or lines[0]["kind"]!="line" or lines[0]["construction"] is not False:
        raise ValueError("sketched bend source line differs")
    line=lines[0]
    if not ((Vector(line["start_mm"],[20,0,1]) and Vector(line["end_mm"],[20,20,1])) or
            (Vector(line["end_mm"],[20,0,1]) and Vector(line["start_mm"],[20,20,1]))):
        raise ValueError("sketched bend line endpoints differ")
    data=observed["jog"]; point=data["fixed_point_mm"]; plane=data["plane_params_m"] if "plane_params_m" in data else data["fixed_plane_m"]
    if (not Near(data["angle_rad"],pi/2) or data["position_type"]!=1 or data["reverse"] is not False
            or not Near(data["radius_m"],.001) or not Near(data["offset_m"],.005) or data["offset_type"]!=1 or data["dimension_position"]!=3 or data["fixed_projected_length"] is not False
            or not Vector(data["fixed_normal"],[0,0,1]) or data["fixed_owner"]!="RecipeFeature"
            or not isinstance(point,list) or len(point)!=3 or not 0<point[0]<20 or not 0<=point[1]<=20 or not Near(point[2],1)
            or not isinstance(plane,list) or len(plane)!=6 or not PlaneNormal(plane[:3],[0,0,1]) or not Near(plane[5]*1000,1)
            or sheet["auto_relief"] is not True or sheet["relief_type"]!=1):
        raise ValueError("sketched bend settings or fixed side differ")
    a=20-3*pi/8; cylinders=observed["bend_cylinders"]
    if len(cylinders)!=4: raise ValueError("jog cylinder roster differs")
    for x,z in ((a,2),(a+3,4)):
        for radius in (1,2):
            matches=[c for c in cylinders if Near(c["radius_mm"],radius) and Near(c["area_mm2"],10*pi*radius)
                     and Vector(c["axis_point_mm"][::2],[x,z]) and (Vector(c["axis_direction"],[0,1,0]) or Vector(c["axis_direction"],[0,-1,0]))]
            if len(matches)!=1: raise ValueError("jog cylinder geometry differs")
