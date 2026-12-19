# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Near, Vector


def CheckFaceEdit(case, observed):
    expected=ExpectedRecipe(case); op=case["options"]["program"]["operation"]; move=op["method"]=="translate"; rotate=op["method"]=="rotate"; value=op.get("value_mm",0)
    if (observed["body_count"]!=1 or observed["surface_body_count"]!=0
            or not CheckBody(observed["result_body"],None,sum(expected["bounds_mm"],[]),expected["center_of_mass_mm"],expected["volume_mm3"])):
        raise ValueError("face edit solid geometry differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    if (len(names)!=len(set(names)) or not {"SeedProfile","SeedFeature","RecipeFeature"}<=set(names)
            or any(f["suppressed"] is not False or f["warning"] is not False or f["error_code"]!=0 for f in features)):
        raise ValueError("face edit feature tree differs")
    feature=next(f for f in features if f["name"]=="RecipeFeature"); native=observed["face_edit"]
    if (feature["type"]!="MoveFace" or "SeedFeature" not in feature["parents"] or native["move_type"]!=(2 if rotate else 1 if move else 0)
            or native["reverse"] is not False or len(native["faces"])!=1):
        raise ValueError("face edit mode or source roster differs")
    face=native["faces"][0]; normal=[1,0,0] if move or rotate else [0,0,1]; position=40 if move or rotate else 10
    plane=face["plane_params_m"]
    if (face["owner_equality"]!=1 or not Vector(face["normal"],normal) or not Near(face["area_mm2"],200 if move or rotate else 800)
            or not isinstance(plane,list) or len(plane)!=6 or not (Vector(plane[:3],normal) or Vector([-n for n in plane[:3]],normal))
            or not Near(sum(normal[i]*plane[i+3]*1000 for i in range(3)),position)):
        raise ValueError("face edit does not own the original written seed face")
    if rotate:
        axis=native.get("axis_endpoints_mm")
        if (not Vector(native.get("rotation"),[.04,0,0,0,pi/36,0]) or not isinstance(axis,list) or len(axis)!=2
                or not ((Vector(axis[0],[40,0,0]) and Vector(axis[1],[40,20,0])) or (Vector(axis[1],[40,0,0]) and Vector(axis[0],[40,20,0])))):
            raise ValueError("face rotation axis or angle differs")
    elif move:
        if not Vector(native["translation_m"],[value*.001,0,0]): raise ValueError("face translation differs")
    elif not Near(native["distance_m"],value*.001): raise ValueError("face offset differs")
    if observed["units_code"]!=5: raise ValueError("face edit display units differ")
