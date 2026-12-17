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

from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe
from tests.Research.Inference.Authoring.SolidWorks.CompileCapture import CompileCapture


# malformed reference inputs must fail through the real native compiler before application startup
@CaseMark.parametrize(
    "ChangeKind", ("recipe", "seed", "driver", "edit", "variant", "binding")
)
def CheckRefGuard(TmpPath: FilePath, ChangeKind: str) -> None:
    Compiled = RunProbe(TmpPath, "compile", {"recipe": "plane-offset"})
    assert Compiled.returncode == 0, Compiled.stderr
    CaseValue = DecodeJson(Compiled.stdout)
    Program = CaseValue["options"]["program"]
    if ChangeKind == "recipe":
        CaseValue["recipe"] = "ref-com"
    elif ChangeKind == "seed":
        Program["seed"]["seed_height_mm"] = 12
    elif ChangeKind == "driver":
        CaseValue["parameters"]["offset_mm"] = 16
    elif ChangeKind == "edit":
        Program["edits"][0]["value"] = 26
    elif ChangeKind == "variant":
        Program["variants"][0]["program"]["profile"]["parameters"]["offset_mm"] = 17
    else:
        Program["bindings"]["offset_mm"]["owner"] = "SeedFeature"
    CasePath = TmpPath / "Case.json"
    _ = CasePath.write_text(EncodeJson(CaseValue), encoding="utf-8")
    Process = CompileCapture(CasePath, TmpPath / "NeverCreated")
    assert Process.returncode != 0, Process.stdout
    assert not (TmpPath / "NeverCreated").exists()
