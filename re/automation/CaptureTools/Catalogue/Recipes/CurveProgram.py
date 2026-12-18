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


def CurveProgram(case, descriptor):
    seed=None
    if descriptor["seed"] is not None:
        kind=descriptor["seed"]
        path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
        if path.is_symlink() or not path.is_file(): raise ValueError("curve seed source is not a regular file")
        raw=path.read_bytes()
        if len(raw)>4*1024*1024: raise ValueError("seed source exceeds limit")
        pin=sha256(dumps(loads(raw)["seeds"][kind],sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
        if pin!={"cylinder":"cedfbf9eabcac564ec8966a1c9cde50bb31b30e44eaa442e9c95ce7dbcebbcc1","block":"f08a4a1dea51c0b61ca84e11ff28d1d058eac440fcfaa4d9b27fb9dc25b546dd"}[kind]: raise ValueError("written curve seed changed")
        seed={"kind":kind,"source_sha256":pin}
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":seed,
            "profile":{"kind":"curve_source","recipe":case["recipe"]},
            "operation":{"kind":"reference_curve","method":case["recipe"].removeprefix("curve-"),"effect":descriptor["effect"],"feature_name":"CurveFeature"},"bindings":{}}
