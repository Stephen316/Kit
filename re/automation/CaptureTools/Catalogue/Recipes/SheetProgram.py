# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from json import dumps, loads
from pathlib import Path


def SheetProgram(case, descriptor):
    if case["recipe"] in ("sm-flat-pattern", "sm-flatten", "sm-bend-lines", "sm-flat-config", "sm-unfold", "sm-fold"):
        from CaptureTools.Catalogue.Recipes.RecipeRows import RecipeHash
        edge_pin=RecipeHash("sm-edge-flange")
        if edge_pin!="ef589b8dc8116088f7d9ee10466555a0e8249669aa22b5e45802d30b3918e893": raise ValueError("written edge flange changed")
        path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
        if path.is_symlink() or not path.is_file(): raise ValueError("sheet seed source is not a regular file")
        raw=path.read_bytes()
        if len(raw)>4*1024*1024: raise ValueError("sheet seed source exceeds limit")
        seed=loads(raw)["seeds"]["sheet"]
        pin=sha256(dumps(seed,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
        if pin!="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad": raise ValueError("written sheet seed changed")
        if case["recipe"] in ("sm-unfold", "sm-fold"):
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"edge_flange","source_sha256":edge_pin,"sheet_sha256":pin},
                    "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                    "operation":{"kind":"sheet_fold_operation","mode":"unfold" if case["recipe"]=="sm-unfold" else "fold","effect":"none","feature_name":"UnfoldFeature" if case["recipe"]=="sm-unfold" else "FoldFeature"},"bindings":{}}
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"edge_flange","source_sha256":edge_pin,"sheet_sha256":pin},
                "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                "operation":{"kind":"sheet_flat_config" if case["recipe"]=="sm-flat-config" else "sheet_flat_pattern","effect":"none","feature_name":"FlatPatternFeature"},"bindings":{}}
    if case["recipe"] == "sm-convert":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":None,
                "profile":{"kind":"plate_rectangle","width_mm":40,"height_mm":20,"depth_mm":1},
                "operation":{"kind":"sheet_convert","effect":"none","feature_name":"RecipeFeature"},"bindings":{}}
    if case["recipe"] in ("sm-parameters", "sm-tab", "sm-cross-break", "sm-edge-flange", "sm-break-corner", "sm-sketched-bend", "sm-jog"):
        path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
        if path.is_symlink() or not path.is_file(): raise ValueError("sheet seed source is not a regular file")
        raw=path.read_bytes()
        if len(raw)>4*1024*1024: raise ValueError("sheet seed source exceeds limit")
        seed=loads(raw)["seeds"]["sheet"]
        pin=sha256(dumps(seed,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
        if pin!="1890d8ea4e4ea79b698fecdd53f99a51e73cbf0ad6b13beb3fcfe50376c72bad": raise ValueError("written sheet seed changed")
        if case["recipe"]=="sm-jog":
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                    "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                    "operation":{"kind":"sheet_jog","angle_deg":90,"offset_mm":5,"effect":"adds","feature_name":"JogFeature"},"bindings":{}}
        if case["recipe"]=="sm-sketched-bend":
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                    "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                    "operation":{"kind":"sheet_sketched_bend","angle_deg":90,"radius_mm":1,"effect":"adds","feature_name":"SketchedBendFeature"},"bindings":{}}
        if case["recipe"]=="sm-break-corner":
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                    "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                    "operation":{"kind":"sheet_break_corner","distance_mm":case["parameters"]["distance_mm"],"effect":"removes","feature_name":"BreakCornerFeature"},
                    "bindings":{"distance_mm":{"owner":"BreakCornerFeature","field":"corner.distance"}}}
        if case["recipe"]=="sm-edge-flange":
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                    "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                    "operation":{"kind":"sheet_edge_flange","angle_deg":90,"length_mm":10,"effect":"adds","feature_name":"EdgeFlangeFeature"},"bindings":{}}
        if case["recipe"]=="sm-cross-break":
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                    "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                    "operation":{"kind":"sheet_cross_break","angle_deg":1,"effect":"keeps","feature_name":"CrossBreakFeature"},"bindings":{}}
        if case["recipe"]=="sm-tab":
            return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                    "profile":{"kind":"sheet_tab_rectangle","origin_mm":[40,5,1],"width_mm":10,"height_mm":10},
                    "operation":{"kind":"sheet_tab","effect":"adds","feature_name":"RecipeFeature"},"bindings":{}}
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"sheet","source_sha256":pin},
                "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
                "operation":{"kind":"sheet_parameters","thickness_mm":case["parameters"]["thickness_mm"],"radius_mm":2,"k_factor":.4,
                             "effect":"keeps","feature_name":"RecipeSheetParameters"},
                "bindings":{"thickness_mm":{"owner":"RecipeSheetParameters","field":"sheet.thickness"}}}
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":None,
            "profile":{"kind":"sheet_rectangle","width_mm":40,"height_mm":20},
            "operation":{"kind":"sheet_base","thickness_mm":case["parameters"]["thickness_mm"],"radius_mm":1,"k_factor":.5,
                         "effect":"none","feature_name":"RecipeFeature"},
            "bindings":{"thickness_mm":{"owner":"RecipeFeature","field":"sheet.thickness"}}}
