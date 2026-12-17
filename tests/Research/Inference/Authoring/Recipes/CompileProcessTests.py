# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import loads as DecodeJson
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonExe

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot
from tests.Research.Inference.Authoring.Recipes.CompileCases import (
    KCompileCases,
    KFixedOperations,
    KInvalidCases,
)
from tests.Research.Inference.Authoring.Recipes.RunProbe import RunProbe
from tests.Research.Inference.Authoring.Recipes.Fillet.BadInputs import KFilletCases
from tests.Research.Inference.Authoring.Recipes.Chamfer.BadInputs import KChamferCases
from tests.Research.Inference.Authoring.Recipes.Hole.BadInputs import KHoleCases
from tests.Research.Inference.Authoring.Recipes.Shell.BadInputs import KShellCases
from tests.Research.Inference.Authoring.Recipes.Move.BadInputs import KMoveCases
from tests.Research.Inference.Authoring.Recipes.Scale.BadInputs import KScaleCases
from tests.Research.Inference.Authoring.Recipes.Draft.BadInputs import KDraftCases
from tests.Research.Inference.Authoring.Recipes.Mirror.BadInputs import KMirrorCases


# real process compilation must produce canonical complete programs and accept only its own unchanged recomputation
@CaseMark.parametrize("RecipeKey,Params", KCompileCases)
def CheckCompile(TmpPath: FilePath, RecipeKey: str, Params: dict[str, float]) -> None:
    Process = RunProbe(TmpPath, "compile", {"recipe": RecipeKey, "parameters": Params})
    assert Process.returncode == 0, Process.stderr
    Compiled = DecodeJson(Process.stdout)
    assert set(Compiled) == {"recipe", "parameters", "options"}
    assert Compiled["recipe"] == RecipeKey
    assert all(
        Compiled["parameters"][ParamName] == Value
        for ParamName, Value in Params.items()
    )
    Program = Compiled["options"]["program"]
    assert Program["schema"] == 1 and type(Program["schema"]) is int
    assert Program["operation"]["kind"] == {
        "hole-simple": "simple_hole",
        "draft-neutral": "draft_neutral",
        "scale-body": "scale_body",
        "move-body": "move_body",
        "mirror-body": "mirror_body",
        "split-body": "body_operation",
        "pattern-linear": "feature_pattern",
        "pattern-circular": "feature_pattern",
        **KFixedOperations,
    }.get(RecipeKey, RecipeKey.split("-", 1)[0])
    if RecipeKey == "shell":
        assert Program["operation"]["thin"] is None
        assert Program["operation"]["thickness_mm"] == Params["thickness_mm"]
        assert Program["operation"]["outward"] is False
    assert set(Program["bindings"]) == set(Compiled["parameters"])
    if RecipeKey in KFixedOperations:
        assert Compiled["parameters"] == {}
        assert Program["edits"] == []
        assert Program["seed"]["source_sha256"]
    else:
        assert Program["edits"]
    Repeated = RunProbe(TmpPath, "compile", Compiled)
    assert Repeated.returncode == 0, Repeated.stderr
    assert DecodeJson(Repeated.stdout) == Compiled


# unsupported controls are rejected by a fresh interpreter before native authoring can be scheduled
@CaseMark.parametrize(
    "CaseValue",
    KInvalidCases
    + KFilletCases
    + KChamferCases
    + KHoleCases
    + KShellCases
    + KMoveCases
    + KScaleCases
    + KDraftCases
    + KMirrorCases,
)
def CheckBadInputs(TmpPath: FilePath, CaseValue: dict[str, object]) -> None:
    Process = RunProbe(TmpPath, "compile", CaseValue)
    assert Process.returncode != 0
    assert "ValueError" in Process.stderr
    assert not Process.stdout.strip()


# the reserved program field cannot alter operation identity source binding or parameter ownership
@CaseMark.parametrize("Fault", ("schema", "effect", "owner", "source"))
def CheckProgramPin(TmpPath: FilePath, Fault: str) -> None:
    Process = RunProbe(TmpPath, "compile", {"recipe": "extrude-midplane"})
    assert Process.returncode == 0, Process.stderr
    Compiled = DecodeJson(Process.stdout)
    Program = Compiled["options"]["program"]
    if Fault == "schema":
        Program["schema"] = True
    elif Fault == "effect":
        Program["operation"]["effect"] = "cut"
    elif Fault == "owner":
        Program["bindings"]["depth_mm"]["owner"] = "UnrelatedFeature"
    else:
        Program["recipe_sha256"] = "0" * 64
    Repeated = RunProbe(TmpPath, "compile", Compiled)
    assert Repeated.returncode != 0
    assert "exact recipe recomputation" in Repeated.stderr


# exercise compiled dependencies and both document readback rosters in the shared process suite
def CheckDocuments(TmpPath: FilePath) -> None:
    Script = (
        KRepoRoot
        / "re/automation/CaptureTools/Catalogue/SolidWorks/CheckDocumentContract.py"
    )
    Result = RunProcess(
        [PythonExe, "-I", "-B", str(Script)],
        cwd=TmpPath,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert Result.returncode == 0, Result.stderr
    assert "assembly state controls 2" in Result.stdout
    assert "assembly-demonstrator 4 archive checks and 8 refusals" in Result.stdout
    assert "drawing-demonstrator 7 archive checks and 8 refusals" in Result.stdout


# controller replay must isolate a rejected prerequisite from the independent drawing
def CheckDocJobs(TmpPath: FilePath) -> None:
    Script = KRepoRoot / "re/automation/InferenceGrid/Authoring/CheckDocumentJobs.py"
    Result = RunProcess(
        [PythonExe, "-I", "-B", str(Script)],
        cwd=TmpPath,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Result.returncode == 0, Result.stderr
    assert "prepared ['drawing']" in Result.stdout
    assert "assembly" in Result.stdout
