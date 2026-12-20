# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import PlaneNormal, CheckBody, FlatPatternMember, Near, Vector


def CheckSheetTab(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("sheet tab solid differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedSheet","RecipeProfile","RecipeFeature"}<=set(names)
            or any((f["suppressed"] is not False and not FlatPatternMember(f, features)) or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("sheet tab feature tree differs")
    owner=next(f for f in features if f["name"]=="RecipeFeature"); seed=next(f for f in features if f["name"]=="SeedSheet")
    if (owner["type"]!="SMBaseFlange" or "RecipeProfile" not in owner["parents"] or seed["type"]!="SMBaseFlange"
            or "SeedProfile" not in seed["parents"] or sum(f["type"]=="SheetMetal" for f in features)!=1
            or any(f["type"] in {"OneBend","SketchBend","SM3dBend","EdgeFlange","SMMiteredFlange","Hem","Jog","LoftedBend"} for f in features)):
        raise ValueError("sheet tab ownership or bend roster differs")
    profile=observed["profile"]; entities=profile["entities"]
    edges=[([40,5,1],[50,5,1]),([50,5,1],[50,15,1]),([50,15,1],[40,15,1]),([40,15,1],[40,5,1])]
    if profile["fully_defined"] is not True or len(entities)!=4: raise ValueError("tab profile is not fully defined")
    for first,last in edges:
        matches=[e for e in entities if e["kind"]=="line" and e["construction"] is False and
                 ((Vector(e["start_mm"],first) and Vector(e["end_mm"],last)) or
                  (Vector(e["start_mm"],last) and Vector(e["end_mm"],first)))]
        if len(matches)!=1: raise ValueError("tab profile geometry differs")
    support=observed["tab_support"]; plane=support["plane_params_m"]
    if (support["owner_equality"]!=1 or not Vector(support["normal"],[0,0,1]) or not Near(support["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not PlaneNormal(plane[:3],[0,0,1]) or not Near(plane[5]*1000,1)):
        raise ValueError("tab support is not the seed top face")
    sheet=observed["sheet"]
    if (sheet["is_sheet_metal"] is not True or sheet["cylindrical_face_count"]!=0 or sheet["allowance_type"]!=2
            or not Near(sheet["base_thickness_m"]*1000,1) or not Near(sheet["sheet_thickness_m"]*1000,1)
            or not Near(sheet["bend_radius_m"]*1000,1) or not Near(sheet["k_factor"],.5)
            or sheet["auto_relief"] is not True or sheet["relief_type"]!=1):
        raise ValueError("tab sheet parameters or bend geometry differ")
    if observed["units_code"]!=5: raise ValueError("sheet tab display units differ")
