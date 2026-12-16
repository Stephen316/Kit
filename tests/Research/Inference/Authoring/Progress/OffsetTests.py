# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as EncodeJson, loads as DecodeJson
from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.Research.Inference.Authoring.RunProgress import RunProgress
from tests.Research.Inference.Authoring.Recipes.RunCatalogue import RunCatalogue


# offset reversal must remain independent of extrusion direction through compiler and catalogue process boundaries
@CaseMark.parametrize("Offset", (-7.319, 7.319))
@CaseMark.parametrize("Direction", (-1, 1))
def CheckOffset(TmpPath: FilePath, Offset: float, Direction: int) -> None:
    Params = {"offset_mm": Offset, "depth_mm": 13.127}
    Process = RunProgress(
        TmpPath,
        {
            "recipe": "extrude-offset-start",
            "parameters": Params,
            "options": {"direction": Direction},
        },
    )
    assert Process.returncode == 0, Process.stderr
    Prepared = DecodeJson(Process.stdout)
    Compiled = Prepared["case"]
    assert Compiled["options"]["direction"] == Direction
    StartValue = Compiled["options"]["program"]["operation"]["start"]
    assert StartValue == {
        "kind": "offset",
        "offset_mm": abs(Offset),
        "reverse": Offset < 0,
    }
    CasePath = TmpPath / "Cases.json"
    _ = CasePath.write_text(
        EncodeJson(
            {
                "schema_version": 1,
                "cases": [
                    {
                        "application": "solidworks",
                        "feature": Prepared["feature"],
                        "parameters": Params,
                        "options": {"direction": Direction},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    Planned = RunCatalogue(
        TmpPath, "--capture-mode", "discovery", "--authoring-cases", CasePath
    )
    assert Planned.returncode == 0, Planned.stderr
    PlanValue = DecodeJson((TmpPath / "Run/AuthoringPlan.json").read_bytes())
    (Sample,) = PlanValue["samples"].values()
    assert {
        Field: Value for Field, Value in Sample["case"].items() if Field != "id"
    } == Compiled
    assert not (TmpPath / "Run/Store").exists()
