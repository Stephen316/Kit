# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import isclose


# typed hole end conditions and driving placement must survive saving independently of coincident material moments

def CheckHole(Program, Feature, Observed):
    Operation = Program["operation"]
    Reading = Feature["operation"]
    Through = Operation["end"]["kind"] == "through_all"
    if not isinstance(Reading, dict) or Feature["type"] != "SketchHole" or not {"RecipeProfile", "SeedFeature"} <= set(Feature["parents"]):
        raise ValueError("SOLIDWORKS simple hole lost its typed feature or seed profile dependencies")
    Expected = {"kind": "simple_hole", "type": 1 if Through else 0, "reverse_direction": False, "draft": False, "feature_scope": True, "auto_select": False}
    if any(Reading[Name] != Value for Name, Value in Expected.items()) or not isclose(
        Reading["diameter_m"], Operation["diameter_mm"] / 1000, rel_tol=1e-9, abs_tol=1e-9
    ) or not Through and not isclose(Reading["depth_m"], Operation["end"]["depth1_mm"] / 1000, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("SOLIDWORKS native simple hole definition differs")
    if type(Reading.get("scope_body_count")) is not int or Reading["scope_body_count"] != 1 or Reading.get("scope_body_names") != ["SeedBody"]:
        raise ValueError("SOLIDWORKS simple hole lacks its explicit affected body witness")
    Profile = next(Owner for Owner in Observed["feature_tree"] if Owner["name"] == "RecipeProfile")
    for Name in ("center_u_mm", "center_v_mm"):
        Dimensions = [Dimension for Dimension in Profile["dimensions"] if Dimension["name"] == Name]
        if len(Dimensions) != 1 or Dimensions[0]["driven_state"] != 2 or not isclose(Dimensions[0]["system_value"], .01, rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError("SOLIDWORKS hole center lacks its written driving coordinate")
