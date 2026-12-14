# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from json import loads as DecodeJson
from os import environ as ProcessEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonBinary, platform as HostPlatform

from pytest import mark as MarkTests
from tests.Research.Inference.Scope.CatalogueSdkBase import StageBaseline

# preserved native controls need the existing explicit corpus opt in before shared runners read them
KCorpusChoice = ProcessEnv.get("KIT_CATALOGUE_DECODER_CORPUS")

# this grammar repair must compare against its exact unchanged decoder ancestor
KBaselineRev = "fef053f7d7ff3f09fb457c9d734ae4b937fe6042"

# native binding checks need both the new cohort and authentic unresolved controls
KCorpusRoots = (
    FilePath("D:/KitRuns/FutureCatalogueQualificationPendingRun01/Catalogue"),
    FilePath("D:/KitRuns/ContinuousCatalogue20261205/Catalogue"),
)

# source identity must stay tied to this checkout rather than a neighboring mutable branch
KRepoRoot = FilePath(__file__).resolve().parents[4]


# real archive processes must advance only the measured record grammar while preserving every public finding
@MarkTests.skipif(
    HostPlatform != "win32" or not KCorpusChoice,
    reason="preserved Windows catalogue corpus is not configured",
)
def CheckDistances(TmpPath: FilePath) -> None:
    assert KCorpusChoice == "retained-programmes"
    assert all(RunPath.is_dir() for RunPath in KCorpusRoots)
    StageBaseline(KRepoRoot, TmpPath / "BaselineSource", Revision=KBaselineRev)
    CommandArgs = [
        PythonBinary,
        "-B",
        str(KRepoRoot / "re/automation/Acceptance/SketchG2Decode/Probe.py"),
        "--baseline-root",
        str(TmpPath / "BaselineSource"),
        "--output",
        str(TmpPath / "Proof"),
    ]
    for RunPath in KCorpusRoots:
        CommandArgs.extend(("--run", str(RunPath)))
    Result = RunProcess(
        CommandArgs,
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=False,
        timeout=1200,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
    Receipt = DecodeJson((TmpPath / "Proof/Receipt.json").read_text(encoding="utf-8"))
    assert len(Receipt["checks"]) == 64
    assert len(Receipt["genuine_unknown_controls"]) == 2
    assert len(Receipt["refusals"]["cases"]) == 6
    assert Receipt["typed_progress"]
    assert Receipt["originals_unchanged"] is True
    assert Receipt["native_executed"] is False
    assert Receipt["portable_complete"] is False
