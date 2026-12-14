# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import loads as DecodeJson
from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe


# decimal regressions must retain their exact geometry through every compiled native variant
@CaseMark.parametrize("Diameter", (19.124, 19.261, 19.672))
def CheckCirclePlan(TmpPath: FilePath, Diameter: float) -> None:
    Process = RunProbe(
        TmpPath,
        "compile",
        {
            "recipe": "extrude-up-to",
            "parameters": {"diameter_mm": Diameter, "plane_z_mm": 30.0},
        },
    )
    assert Process.returncode == 0, Process.stderr
    Compiled = DecodeJson(Process.stdout)
    Program = Compiled["options"]["program"]
    assert Program["profile"]["diameter_mm"] == Diameter
    assert Program["profile"]["origin_mm"] == [20.0, 10.0, 10.0]
    assert Program["seed"]["depth_mm"] == 20.0
    Variants = Program["variants"]
    assert [Entry["name"] for Entry in Variants] == [
        "units-inch",
        "basis-yz",
        "basis-xz",
    ]
    assert [Entry["options"]["basis"] for Entry in Variants] == ["XY", "YZ", "XZ"]
    for Entry in Variants:
        assert Entry["parameters"]["diameter_mm"] == Diameter
        assert Entry["program"]["profile"] == Program["profile"]
        assert Entry["program"]["bindings"]["diameter_mm"] == {
            "owner": "RecipeProfile",
            "field": "profile.diameter_mm",
        }
