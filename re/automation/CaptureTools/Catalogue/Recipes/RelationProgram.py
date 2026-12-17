# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.


def RelationProgram(CaseValue, Descriptor):
    return {
        "schema": 1,
        "recipe_sha256": Descriptor["written_recipe_sha256"],
        "seed": (
            {"kind": "block", "width_mm": 40, "depth_mm": 20, "height_mm": 10}
            if CaseValue["recipe"] == "rel-normal"
            else None
        ),
        "profile": {
            "kind": "relation_geometry",
            "support": "plane",
            "origin_mm": [0, 0, 0],
            "recipe": CaseValue["recipe"],
            "parameters": {},
        },
        "operation": {
            "kind": "sketch_relation",
            "effect": Descriptor["effect"],
            "feature_name": "RecipeProfile",
        },
        "bindings": {},
    }
