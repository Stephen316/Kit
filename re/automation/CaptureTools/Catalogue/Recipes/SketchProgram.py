# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.


def SketchProgram(CaseValue, Descriptor):
    profile = {
        "kind": "sketch_geometry",
        "support": "space" if CaseValue["recipe"] == "sketch-3d" else "plane",
        "origin_mm": [0, 0, 0],
        "recipe": CaseValue["recipe"],
        "parameters": CaseValue["parameters"],
    }
    if "fixed_focus_mm" in Descriptor and CaseValue["recipe"] != "parabola":
        focus = Descriptor["fixed_focus_mm"]
        if type(focus) not in (int, float) or not 1 <= focus <= 100:
            raise ValueError("fixed parabola focus must be in [1, 100] mm")
        profile["fixed_focus_mm"] = focus
    if "fixed_ellipse_angles_deg" in Descriptor:
        start, end = Descriptor["fixed_ellipse_angles_deg"]
        if any(type(value) not in (int, float) or not 0 <= value < 360 for value in (start, end)) or start == end:
            raise ValueError("invalid fixed ellipse angles")
        profile["fixed_ellipse_angles_deg"] = [start, end]
    return {
        "schema": 1,
        "recipe_sha256": Descriptor["written_recipe_sha256"],
        "seed": None,
        "profile": profile,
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
