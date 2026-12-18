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


def SurfaceExtendProgram(case, descriptor):
    path=Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
    if path.is_symlink() or not path.is_file(): raise ValueError("surface seed source is not a regular file")
    raw=path.read_bytes()
    if len(raw)>4*1024*1024: raise ValueError("seed source exceeds limit")
    pin=sha256(dumps(loads(raw)["seeds"]["surface"],sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    if pin!="f9c04e866725bb469511ba3d2648f66933e3c07590ee8d0a96124d2d32f2a164": raise ValueError("written surface seed changed")
    return {"schema":1,"recipe_sha256":descriptor["written_recipe_sha256"],"seed":{"kind":"surface","source_sha256":pin},
            "profile":{"kind":"rectangle","width_mm":40,"height_mm":20},
            "operation":{"kind":"extend_surface","distance_mm":case["parameters"]["distance_mm"],"effect":"none","feature_name":"ExtendSurfaceFeature"},
            "bindings":{"distance_mm":{"owner":"ExtendSurfaceFeature","field":"surface.distance"}}}
