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
from CaptureTools.Catalogue.Recipes.BodyOpsProgram import SEEDS


def FaceEditProgram(case, descriptor):
    path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
    if path.is_symlink() or not path.is_file(): raise ValueError("block seed source is not a regular file")
    raw=path.read_bytes()
    if len(raw)>4*1024*1024: raise ValueError("seed source exceeds limit")
    seed=loads(raw)["seeds"]["block"]
    if sha256(dumps(seed,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()!=SEEDS["block"]:
        raise ValueError("written block seed changed")
    if descriptor["operation"]=="cut_sweep":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
                "profile":{"kind":"sweep_cut_circle","diameter_mm":4,"path_length_mm":40},
                "operation":{"kind":"cut_sweep","effect":"removes","feature_name":"CutSweepFeature"},"bindings":{}}
    if descriptor["operation"]=="convert_face_edges":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
                "profile":{"kind":"face_seed","recipe":case["recipe"]},"operation":{"kind":"convert_face_edges","effect":"keeps","feature_name":"ConvertedSketch"},"bindings":{}}
    if descriptor["operation"]=="center_of_mass_reference":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
                "profile":{"kind":"face_seed","recipe":case["recipe"]},"operation":{"kind":"center_of_mass_reference","width_mm":case["parameters"]["seed_width_mm"],"effect":"keeps","feature_name":"MassReference"},
                "bindings":{"seed_width_mm":{"owner":"SeedProfile","field":"profile.width_mm"}}}
    if descriptor["operation"]=="face_sketch":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
                "profile":{"kind":"face_seed","recipe":case["recipe"]},"operation":{"kind":"face_sketch","effect":"keeps","feature_name":"FaceSketch"},"bindings":{}}
    if descriptor["operation"]=="face_delete":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
                "profile":{"kind":"face_seed","recipe":case["recipe"]},"operation":{"kind":"face_delete","mode":{"delete-face":"delete","delete-fill-face":"fill","delete-patch-face":"patch"}[case["recipe"]],"effect":descriptor["effect"],"feature_name":"RecipeFeature"},"bindings":{}}
    if case["recipe"]=="rotate-face":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
                "profile":{"kind":"face_seed","recipe":"rotate-face"},"operation":{"kind":"face_edit","method":"rotate","effect":"adds","feature_name":"RecipeFeature"},"bindings":{}}
    name=next(iter(case["parameters"])); value=case["parameters"][name]
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":SEEDS["block"]},
            "profile":{"kind":"face_seed","recipe":case["recipe"]},
            "operation":{"kind":"face_edit","method":"translate" if name=="dx_mm" else "offset","value_mm":value,"effect":"adds","feature_name":"RecipeFeature"},
            "bindings":{name:{"owner":"RecipeFeature","field":"face.distance"}}}
