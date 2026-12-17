# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.


def SketchProgram(CaseValue, Descriptor):
    return {
        "schema": 1,
        "recipe_sha256": Descriptor["written_recipe_sha256"],
        "seed": None,
        "profile": {
            "kind": "sketch_geometry",
            "support": "space" if CaseValue["recipe"] == "sketch-3d" else "plane",
            "origin_mm": [0, 0, 0],
            "recipe": CaseValue["recipe"],
            "parameters": CaseValue["parameters"],
        },
        "operation": {
            "kind": "sketch",
            "effect": "none",
            "feature_name": "RecipeProfile",
        },
        "bindings": {
            Name: {"owner": "RecipeProfile", "field": "profile." + Name}
            for Name in CaseValue["parameters"]
        },
    }
