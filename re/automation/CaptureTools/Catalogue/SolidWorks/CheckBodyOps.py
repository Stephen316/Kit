# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from CaptureTools.Catalogue.Recipes.ExpectedRecipe import ExpectedRecipe
from CaptureTools.Catalogue.SolidWorks.CheckCombine import CheckBody, Vector, Near


def CheckBodyOps(case, observed):
    expected=ExpectedRecipe(case); method=expected["semantic"]["method"]
    bodies=observed["result_bodies"]
    if observed["body_count"]!=expected["body_count"] or observed["surface_body_count"]!=0 or len(bodies)!=expected["body_count"]:
        raise ValueError("body operation result roster differs")
    features=observed["feature_tree"]; names=[f["name"] for f in features]
    required={"RecipeFeature","SeedProfileA","SeedProfileB","SeedFeatureA","SeedFeatureB"} if method=="delete" else {"RecipeFeature","SeedProfile","SeedFeature"} | ({"SplitPlane"} if method=="split" else set())
    if (len(names)!=len(set(names)) or not required<=set(names)
            or any(f["suppressed"] is not False or f["error_code"]!=0 or f["warning"] is not False for f in features)):
        raise ValueError("body operation feature tree differs or has diagnostics")
    feature=next(f for f in features if f["name"]=="RecipeFeature"); native=observed["body_operation"]
    if method=="split":
        x=case["parameters"]["split_x_mm"]
        binding=observed["parameter_bindings"]["split_x_mm"]
        if (feature["type"]!="Split" or "SplitPlane" not in feature["parents"] or native["kind"]!="split"
                or native["consume"] is not False or native["tool_count"]!=1 or native["tool_is_split_plane"] is not True
                or native["result_count"]!=2 or binding["owner"]!="SplitPlane" or binding["field"]!="split_x_mm"
                or binding["driven_state"]!=2 or not Near(binding["value"],x)):
            raise ValueError("split feature tool, result or driver differs")
        left=[b for b in bodies if CheckBody(b,None,[0,0,0,x,20,10],[x/2,10,5],x*200)]
        right=[b for b in bodies if CheckBody(b,None,[x,0,0,40,20,10],[(x+40)/2,10,5],(40-x)*200)]
        if len(left)!=1 or len(right)!=1 or left[0] is right[0]:
            raise ValueError("split body results differ")
    elif method=="delete":
        if (feature["type"]!="DeleteBody" or "SeedFeatureB" not in feature["parents"] or native["kind"]!="delete"
                or native["keep_bodies"] is not False or len(native["sources"])!=1
                or not CheckBody(native["sources"][0],"BodyB",[20,0,0,60,20,10],[40,10,5],8000)
                or not CheckBody(bodies[0],None,[0,0,0,40,20,10],[20,10,5],8000)):
            raise ValueError("delete body source, mode or retained body differs")
    else:
        if (feature["type"]!="MoveCopyBody" or "SeedFeature" not in feature["parents"] or native["kind"]!="move_body"
                or native["transform_type"]!=1 or native["copy"] is not True or native["number_of_copies"]!=1
                or native["body_count"]!=1 or native["body_names"]!=["SeedBody"]
                or not Vector(native["translation_m"],[0,.03,0]) or native["has_transform_reference"] is not False
                or native["has_translation_vertex"] is not False or not Vector(native["rotation_origin_m"],[0,0,0])):
            raise ValueError("copy-body source, transform or native mode differs")
        original=[b for b in bodies if CheckBody(b,None,[0,0,0,40,20,10],[20,10,5],8000)]
        copied=[b for b in bodies if CheckBody(b,None,[0,30,0,40,50,10],[20,40,5],8000)]
        if len(original)!=1 or len(copied)!=1:
            raise ValueError("copy-body individual results differ")
    if observed["units_code"]!=5:
        raise ValueError("body operation display units differ")
