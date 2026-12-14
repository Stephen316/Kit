# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from json import loads as DecodeJson
from os import environ as ProcessEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonBinary, platform as HostPlatform

from pytest import mark as MarkTests
from tests.Research.Inference.Scope.CatalogueSdkBase import KBaselineRev, StageBaseline

# private machine bound corpora require explicit opt in before the complete suite reads them
KCorpusChoice = ProcessEnv.get("KIT_CATALOGUE_DECODER_CORPUS")

# environment selection may choose this known corpus label without controlling filesystem paths
KCorpusRoots = (
    FilePath("D:/KitRuns/ContinuousCatalogue20261205/Catalogue"),
    FilePath("D:/KitRuns/FilletQualification20261205/Catalogue"),
    FilePath("D:/KitRuns/ChamferQualification20261205/Catalogue"),
)

# source discovery must bind both subprocesses to this exact checkout and its accepted ancestor
KRepoRoot = FilePath(__file__).resolve().parents[4]


# actual native archive sdk reads must remove only invented metadata while preserving every genuine unknown
@MarkTests.skipif(
    HostPlatform != "win32" or not KCorpusChoice,
    reason="preserved Windows catalogue corpus is not configured",
)
def CheckArchives(TmpPath: FilePath) -> None:
    assert KCorpusChoice == "retained-programmes"
    assert all(RunPath.is_dir() for RunPath in KCorpusRoots)
    StageBaseline(KRepoRoot, TmpPath / "BaselineSource")
    CommandArgs = [
        PythonBinary,
        "-B",
        str(KRepoRoot / "re/automation/Acceptance/CatalogueDecoderRootCauses/Probe.py"),
        "--baseline-root",
        str(TmpPath / "BaselineSource"),
        "--baseline-revision",
        KBaselineRev,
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
        timeout=600,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
    Receipt = DecodeJson((TmpPath / "Proof/Receipt.json").read_text(encoding="utf-8"))
    assert len(Receipt["checks"]["fixed_archives"]) == 16
    assert len(Receipt["checks"]["unchanged_controls"]) == 22
    assert len(Receipt["checks"]["genuine_unknown_controls"]) == 2
    assert Receipt["checks"]["all_other_unresolved_findings_preserved"] is True
    assert Receipt["native_oracle_used"] is False
