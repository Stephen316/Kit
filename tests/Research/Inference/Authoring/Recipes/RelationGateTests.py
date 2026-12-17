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


# the actual native preflight must refuse tampered programs before reaching any cad launch
@CaseMark.parametrize("ChangeKind", ("pin", "recipe", "parameter", "variant"))
def CheckRelGate(TmpPath: FilePath, ChangeKind: str) -> None:
    Process = RunProbe(TmpPath, "compile", {"recipe": "rel-horizontal"})
    assert Process.returncode == 0, Process.stderr
    CaseValue = DecodeJson(Process.stdout)
    Program = CaseValue["options"]["program"]
    if ChangeKind == "pin":
        Program["recipe_sha256"] = "0" * 64
    elif ChangeKind == "recipe":
        CaseValue["recipe"] = "rel-vertical"
    elif ChangeKind == "parameter":
        CaseValue["parameters"]["length_mm"] = 20
    else:
        Program["variants"][0]["program"]["recipe_sha256"] = "0" * 64
    CasePath = TmpPath / "ConfiguredCase.json"
    _ = CasePath.write_text(EncodeJson(CaseValue), encoding="utf-8")
    Native = CompileCapture(CasePath, TmpPath)
    assert Native.returncode != 0, Native.stdout + Native.stderr
    assert "starting an application" not in Native.stdout
    assert not list(TmpPath.rglob("*.SLDPRT"))


# a public saved-measurement verifier must reject solid measurements substituted for a written relation capture
@CaseMark.parametrize(
    "Recipe", ("rel-horizontal", "rel-normal", "rel-pierce", "rel-equal-curvature")
)
def CheckRelPrism(TmpPath: FilePath, Recipe: str) -> None:
    Process = RunProbe(TmpPath, "prism", {"recipe": Recipe, "compiled": True})
    assert Process.returncode != 0
    assert "SOLIDWORKS relation" in Process.stderr
