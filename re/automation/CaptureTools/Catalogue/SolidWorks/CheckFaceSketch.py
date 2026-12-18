# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isfinite

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckFaceSketch(case, observed):
    expected=ExpectedRecipe(case)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0 or
            not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("face sketch seed solid differs")
    features=observed["feature_tree"]; names=[item["name"] for item in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","FaceSketch"}<=set(names)
            or any(item["suppressed"] is not False or item["warning"] is not False or item["error_code"]!=0 for item in features)):
        raise ValueError("face sketch feature tree differs")
    owner=next(item for item in features if item["name"]=="FaceSketch")
    if owner["type"]!="ProfileFeature" or "SeedFeature" not in owner["parents"]:
        raise ValueError("face sketch support parent differs")
    sketch=observed["face_sketch"]; support=sketch["support"]; plane=support["plane_params_m"]; entities=sketch["entities"]
    if (sketch["fully_defined"] is not True or sketch["is_3d"] is not False or len(entities)!=1
            or entities[0]["kind"]!="circle" or entities[0]["construction"] is not False
            or not Vector(entities[0]["center_mm"],[20,10,10]) or not Near(entities[0]["radius_mm"],3)):
        raise ValueError("face sketch circle differs")
    if (support["owner_equality"]!=1 or not Vector(support["normal"],[0,0,1]) or not Near(support["area_mm2"],800)
            or not isinstance(plane,list) or len(plane)!=6 or not Vector(plane[:3],[0,0,1]) or not Near(plane[5]*1000,10)):
        raise ValueError("face sketch support differs")
    points=sketch["world_to_sketch_mm"]
    if (not isinstance(points,list) or len(points)!=5 or any(not isinstance(p,list) or len(p)!=3 or any(type(v) not in (int,float) or not isfinite(v) for v in p) for p in points)):
        raise ValueError("invalid face sketch transform")
    a,b,c,mid,below=points
    u=[b[i]-a[i] for i in range(3)]; v=[c[i]-a[i] for i in range(3)]
    if (any(not Near(p[2],0) for p in points[:4]) or not Near(sum(x*x for x in u),1600) or not Near(sum(x*x for x in v),400)
            or not Near(sum(x*y for x,y in zip(u,v)),0) or not Vector(mid,[(b[i]+c[i])/2 for i in range(3)])
            or not Near(below[0],a[0]) or not Near(below[1],a[1]) or not Near(abs(below[2]),10)):
        raise ValueError("face sketch transform does not describe the top plane")
    if observed["units_code"]!=5: raise ValueError("face sketch display units differ")
