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

SEED_PIN = "59b4db1aa11959755126479d1349383df3dcea217ccdac2cdaaad6e9817047e8"


def CombineProgram(case, descriptor):
    if case["options"]["variant"] != "baseline":
        raise ValueError("combine supports only its pinned baseline")
    source = Path(__file__).resolve().parents[3] / "FeatureRecipeSpecs.json"
    if source.is_symlink() or not source.is_file():
        raise ValueError("written two-block seed must be a regular source file")
    raw = source.read_bytes()
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("written seed source exceeds limit")
    seed = loads(raw)["seeds"]["two_blocks"]
    digest = sha256(dumps(seed, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()).hexdigest()
    if digest != SEED_PIN:
        raise ValueError("written two-block seed changed")
    return {"schema": 1, "recipe_sha256": descriptor["written_recipe_sha256"],
            "seed": {"kind": "two_blocks", "source_sha256": SEED_PIN},
            "profile": {"kind": "two_blocks", "recipe": case["recipe"]},
            "operation": {"kind": "combine", "method": case["recipe"].removeprefix("combine-"),
                          "effect": "removes", "feature_name": "RecipeFeature"}, "bindings": {}}
