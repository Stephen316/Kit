# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe
from tests.Research.Inference.Authoring.SolidWorks.CompileCapture import CompileCapture


# the real compiler checks sheet programs and interop signatures without launching the native application
@CaseMark.parametrize(
    "Recipe",
    (
        "sm-base-flange",
        "sm-parameters",
        "sm-tab",
        "sm-convert",
        "sm-cross-break",
        "sm-edge-flange",
        "sm-flat-pattern",
        "sm-flatten",
        "sm-bend-lines",
        "sm-flat-config",
        "sm-unfold",
        "sm-fold",
        "sm-break-corner",
        "sm-sketched-bend",
        "sm-jog",
    ),
)
def CheckBuild(TmpPath: FilePath, Recipe: str) -> None:
    Compiled = RunProbe(TmpPath, "compile", {"recipe": Recipe})
    assert Compiled.returncode == 0, Compiled.stderr
    CasePath = TmpPath / "Case.json"
    _ = CasePath.write_text(Compiled.stdout, encoding="utf-8")
    OutputPath = TmpPath / "NeverCreated"
    Process = CompileCapture(CasePath, OutputPath)
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "without starting an application" in Process.stdout
    assert not OutputPath.exists()
