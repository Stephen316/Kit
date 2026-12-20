# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import PlaneNormal, CheckBody, FlatPatternMember, Near, Vector


def CheckSheetBreakCorner(case, observed):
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
            or any(f["type"] in {"OneBend","SketchBend","SM3dBend","EdgeFlange","SMMiteredFlange","Hem","Jog","LoftedBend"} for f in features)):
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
    if (sheet["is_sheet_metal"] is not True or sheet["cylindrical_face_count"]!=0 or sheet["allowance_type"]!=2
            or not Near(sheet["base_thickness_m"]*1000,thickness) or not Near(sheet["sheet_thickness_m"]*1000,thickness)
            or not Near(sheet["bend_radius_m"]*1000,2 if changed else 1) or not Near(sheet["k_factor"],.4 if changed else .5)):
        raise ValueError("sheet thickness, radius, allowance or bend geometry differs")
    if observed["units_code"]!=5: raise ValueError("sheet base display units differ")

    owner=next((f for f in features if f["name"]=="BreakCornerFeature"),None)
    if owner is None or owner["type"]!="BreakCorner" or "RecipeFeature" not in owner["parents"]:
        raise ValueError("break corner feature or seed parent differs")
    data=observed["break_corner"]; plane=data["plane_params_m"] if "plane_params_m" in data else data["source_plane_m"]; distance=case["parameters"]["distance_mm"]
    if (data["type"]!=1 or not Near(data["distance_m"]*1000,distance) or data["centered_on_bend_lines"] is not False
            or data["internal_corners_only"] is not False or data["source_owner_equality"]!=1
            or not Vector(data["source_normal"],[0,0,1]) or not isinstance(plane,list) or len(plane)!=6
            or not PlaneNormal(plane[:3],[0,0,-1]) or not Near(plane[5]*1000,1)
            or sheet["auto_relief"] is not True or sheet["relief_type"]!=1):
        raise ValueError("break corner native distance, source or seed differs")
    from math import sqrt
    faces=observed["break_corner_faces"]
    for x,y in ((-1,-1),(-1,1),(1,-1),(1,1)):
        normal=[x/sqrt(2),y/sqrt(2),0]
        offset=(x*(0 if x<0 else 40)+y*(0 if y<0 else 20)-distance)/sqrt(2)
        matches=[face for face in faces if Vector(face["normal"],normal) and Near(face["area_mm2"],distance*sqrt(2))
                 and isinstance(face["plane_params_m"],list) and len(face["plane_params_m"])==6
                 and PlaneNormal(face["plane_params_m"][:3],normal)
                 and Near(sum(n*p for n,p in zip(normal,face["plane_params_m"][3:]))*1000,offset)]
        if len(matches)!=1: raise ValueError("break corner chamfer faces differ")
