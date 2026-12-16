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


# both tangent states must compile and survive actual catalogue admission at the same driving radius
@CaseMark.parametrize("Variant", ("baseline", "tangent-chain-off"))
def CheckTangent(TmpPath: FilePath, Variant: str) -> None:
    Process = RunProgress(
        TmpPath,
        {
            "recipe": "fillet-constant",
            "parameters": {"radius_mm": 2.731},
            "options": {"variant": Variant},
        },
    )
    assert Process.returncode == 0, Process.stderr
    Prepared = DecodeJson(Process.stdout)
    Compiled = Prepared["case"]
    assert Compiled["options"]["program"]["operation"]["tangent_propagation"] is (
        Variant == "baseline"
    )
    CasePath = TmpPath / "Cases.json"
    _ = CasePath.write_text(
        EncodeJson(
            {
                "schema_version": 1,
                "cases": [
                    {
                        "application": "solidworks",
                        "feature": Prepared["feature"],
                        "parameters": Compiled["parameters"],
                        "options": {"variant": Variant},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    Planned = RunCatalogue(
        TmpPath, "--capture-mode", "qualification", "--authoring-cases", CasePath
    )
    assert Planned.returncode == 0, Planned.stderr
    PlanValue = DecodeJson((TmpPath / "Run/AuthoringPlan.json").read_bytes())
    (Sample,) = PlanValue["samples"].values()
    assert {
        Field: Value for Field, Value in Sample["case"].items() if Field != "id"
    } == Compiled
    assert not (TmpPath / "Run/Store").exists()
