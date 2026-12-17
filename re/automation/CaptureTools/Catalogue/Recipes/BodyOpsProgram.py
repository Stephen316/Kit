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

SEEDS={"block": "f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd",
       "two_blocks": "59b4db1aa11959755126479d1349383df3dcea217ccdac2cdaaad6e9817047e8"}


def BodyOpsProgram(case, descriptor):
    if case["options"]["variant"]!="baseline":
        raise ValueError("body operation supports only its pinned baseline")
    path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError("body seed source is not a regular file")
    raw=path.read_bytes()
    if len(raw)>4*1024*1024:
        raise ValueError("body seed source exceeds limit")
    kind=descriptor["seed"]; seed=loads(raw)["seeds"][kind]
    pin=sha256(dumps(seed,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if pin!=SEEDS[kind]:
        raise ValueError("written body seed changed")
    if case["recipe"] == "split-body":
        return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":kind,"source_sha256":pin},
                "profile":{"kind":"body_seed","recipe":"split-body","split_x_mm":case["parameters"]["split_x_mm"]},
                "operation":{"kind":"body_operation","method":"split","effect":"keeps","feature_name":"RecipeFeature"},
                "bindings":{"split_x_mm":{"owner":"SplitPlane","field":"split_x_mm"}}}
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":kind,"source_sha256":pin},
            "profile":{"kind":"body_seed","recipe":case["recipe"]},
            "operation":{"kind":"body_operation","method":"delete" if case["recipe"]=="delete-body" else "copy",
                         "effect":descriptor["effect"],"feature_name":"RecipeFeature"},"bindings":{}}
