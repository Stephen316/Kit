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

SEED_PIN="f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"


def FixedChamferProgram(case, descriptor):
    if case["options"]["variant"]!="baseline":
        raise ValueError("fixed chamfer supports only its pinned baseline")
    path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError("block seed source is not a regular file")
    raw=path.read_bytes()
    if len(raw)>4*1024*1024:
        raise ValueError("block seed source exceeds limit")
    seed=loads(raw)["seeds"]["block"]
    digest=sha256(dumps(seed,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if digest!=SEED_PIN:
        raise ValueError("written block seed changed")
    face=case["recipe"] in ("chamfer-face-face","chamfer-offset-face")
    from CaptureTools.Catalogue.Recipes.FixedChamferRegistry import KChamferStudyPairs
    pair=KChamferStudyPairs.get(case["recipe"])
    operation={"kind":"fixed_chamfer","method":"distance-distance" if pair else case["recipe"].removeprefix("chamfer-"),"effect":"removes","feature_name":"RecipeFeature"}
    bindings={}
    if pair:
        operation.update(capture_only=True,study_distances_mm=pair)
    if face:
        operation["distance_mm"]=case["parameters"]["distance_mm"]
        bindings={"distance_mm":{"owner":"RecipeFeature","field":"face_chamfer.distance"}}
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"block","source_sha256":digest},
            "profile":{"kind":"block_seed","recipe":case["recipe"]},
            "operation":operation,"bindings":bindings}
