# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import PlaneNormal, CheckBody, FlatPatternMember, Near, Vector


def CheckSheetConvert(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("sheet conversion solid differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","RecipeFeature"}<=set(names)
            or any((f["suppressed"] is not False and not FlatPatternMember(f, features)) or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("sheet conversion feature tree differs")
    owner=next(f for f in features if f["name"]=="RecipeFeature"); seed=next(f for f in features if f["name"]=="SeedFeature")
    if (owner["type"]!="SolidToSheetMetal" or "SeedFeature" not in owner["parents"] or seed["type"]!="Extrusion"
            or "SeedProfile" not in seed["parents"] or not Near(observed["seed_depth_m"],.001)
            or sum(f["type"]=="SheetMetal" for f in features)!=1
            or any(f["type"] in {"OneBend","SketchBend","SM3dBend","EdgeFlange","SMMiteredFlange","Hem","Jog","LoftedBend"} for f in features)):
        raise ValueError("sheet conversion owner, seed or bend roster differs")
    profile=observed["profile"]; entities=profile["entities"]
    edges=[([0,0,0],[40,0,0]),([40,0,0],[40,20,0]),([40,20,0],[0,20,0]),([0,20,0],[0,0,0])]
    if profile["fully_defined"] is not True or len(entities)!=4: raise ValueError("source plate profile is not fully defined")
    for first,last in edges:
        matches=[e for e in entities if e["kind"]=="line" and e["construction"] is False and
                 ((Vector(e["start_mm"],first) and Vector(e["end_mm"],last)) or
                  (Vector(e["start_mm"],last) and Vector(e["end_mm"],first)))]
        if len(matches)!=1: raise ValueError("source plate profile geometry differs")
    conv=observed["conversion"]; face=conv["fixed_face"]; plane=face["plane_params_m"]
    if (not Near(conv["thickness_m"],.001) or conv["keep_body"] is not False or conv["bend_edge_count"]!=0 or conv["rip_sketch_count"]!=0
            or face["owner_equality"]!=1 or not Vector(face["normal"],[0,0,-1]) or not Near(face["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not PlaneNormal(plane[:3],[0,0,-1]) or not Near(plane[5],0)):
        raise ValueError("sheet conversion fixed face or native controls differ")
    sheet=observed["sheet"]; radius=sheet["bend_radius_m"]; k=sheet["k_factor"]
    if (sheet["is_sheet_metal"] is not True or sheet["cylindrical_face_count"]!=0 or not Near(sheet["sheet_thickness_m"],.001)
            or type(radius) not in (int,float) or not isfinite(radius) or radius<=0
            or type(sheet["allowance_type"]) is not int or sheet["allowance_type"] not in (1,2,3,4,5)
            or type(k) not in (int,float) or not isfinite(k) or (sheet["allowance_type"]==2 and not 0<=k<=1)):
        raise ValueError("sheet conversion parameters or bend geometry differ")
    if observed["units_code"]!=5: raise ValueError("sheet conversion display units differ")
