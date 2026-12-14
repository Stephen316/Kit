# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as EncodeJson, loads as DecodeJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import platform as KPlatform

from pytest import mark as CaseMark

from tests.Research.Inference.Authoring.SolidWorks.CompileCapture import CompileCapture
from tests.Research.Inference.Authoring.Recipes.CompileCases import KCompileCases
from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe
from tests.Research.Inference.Authoring.Recipes.Windows.RunBatchProbe import (
    RunBatchProbe,
)
from tests.Research.SupervisorClient import KRepoRoot


# registered native interop must compile and validate every typed program before any application startup
@CaseMark.parametrize("RecipeKey,Params", KCompileCases)
def CheckInterop(TmpPath: FilePath, RecipeKey: str, Params: dict[str, float]) -> None:
    Compiled = RunProbe(TmpPath, "compile", {"recipe": RecipeKey, "parameters": Params})
    assert Compiled.returncode == 0, Compiled.stderr
    CasePath = TmpPath / "Case.json"
    _ = CasePath.write_text(Compiled.stdout, encoding="utf-8")
    OutputPath = TmpPath / "Capture"
    Process = CompileCapture(CasePath, OutputPath)
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "without starting an application" in Process.stdout
    assert not OutputPath.exists()


# the native batch consumer must validate paired and written cases together before launching any application
@CaseMark.parametrize(
    "Recipes,ExtraDepths",
    (
        (("P01", "P03", "P04"), ()),
        (("P02", "extrude-midplane", "P05"), tuple(range(12, 21))),
    ),
)
def CheckBatchTypes(
    TmpPath: FilePath, Recipes: tuple[str, ...], ExtraDepths: tuple[int, ...]
) -> None:
    OutputPath = TmpPath / "Capture"
    Cases: list[dict[str, object]] = [{"recipe": Recipe} for Recipe in Recipes]
    Cases.extend(
        {"recipe": "extrude-midplane", "parameters": {"depth_mm": Depth}}
        for Depth in ExtraDepths
    )
    Prepared = RunBatchProbe(TmpPath, OutputPath, Cases)
    assert Prepared.returncode == 0, Prepared.stderr
    Manifest = FilePath(DecodeJson(Prepared.stdout)["manifest"])
    Process = CompileCapture(Manifest, OutputPath, BatchMode=True)
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert "without starting an application" in Process.stdout
    assert not (OutputPath / "first-owner.json").exists()


# an altered typed program cannot bypass recomputation at the compiled native consumer boundary
def CheckInteropPin(TmpPath: FilePath) -> None:
    Compiled = RunProbe(TmpPath, "compile", {"recipe": "extrude-midplane"})
    assert Compiled.returncode == 0, Compiled.stderr
    CaseValue = DecodeJson(Compiled.stdout)
    CaseValue["options"]["program"]["operation"]["effect"] = "cut"
    CasePath = TmpPath / "Case.json"
    _ = CasePath.write_text(EncodeJson(CaseValue), encoding="utf-8")
    OutputPath = TmpPath / "Capture"
    Process = CompileCapture(CasePath, OutputPath)
    assert Process.returncode != 0
    assert not OutputPath.exists()


# the compiled authoring process must retain the measured profile selection contract on success and failure
@CaseMark.skipif(KPlatform != "win32", reason="Windows Framework compiler")
def CheckRevPick(TmpPath: FilePath) -> None:
    Compiler = FilePath("C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe")
    Output = TmpPath / "RevolveProbe.exe"
    Compile = RunProcess(
        [
            str(Compiler),
            "/nologo",
            f"/out:{Output}",
            str(KRepoRoot / "re/automation/Acceptance/RevolveSelection/Probe.cs"),
            str(
                KRepoRoot
                / "re/automation/CaptureTools/Catalogue/SolidWorks/Programs/RevolveProgram.cs"
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert Compile.returncode == 0, Compile.stdout + Compile.stderr
    Process = RunProcess(
        [str(Output)], capture_output=True, text=True, check=False, timeout=30
    )
    assert Process.returncode == 0, Process.stdout + Process.stderr
    assert (
        "profile-only selection and failure receipt passed for eight process cases"
        in Process.stdout
    )
