# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from json import loads as DecodeJson
from os import environ as ProcessEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonBinary, platform as HostPlatform

from pytest import mark as MarkTests
from tests.Research.Inference.Scope.CatalogueProofSource import StageSource

# the complete suite can replay retained captures only when their original evidence is explicitly configured
KStorePath = ProcessEnv.get("KIT_CATALOGUE_CHECKPOINT_STORE")

# only the explicitly enrolled immutable corpus may be selected by the test environment
KCorpusStores = {
    "D:/KitRuns/ContinuousCatalogue20261205/Catalogue/Store": FilePath(
        "D:/KitRuns/ContinuousCatalogue20261205/Catalogue/Store"
    ),
    "D:/KitRuns/FilletQualification20261205/Catalogue/Store": FilePath(
        "D:/KitRuns/FilletQualification20261205/Catalogue/Store"
    ),
}

# the subprocess must import the exact checkout under test rather than another installed research copy
KRepoRoot = FilePath(__file__).resolve().parents[4]


# controller processes establish cache reuse and checkpoint refusal against real immutable native captures
@MarkTests.skipif(
    HostPlatform != "win32" or not KStorePath,
    reason="original Windows checkpoint corpus is not configured",
)
def CheckReplay(TmpPath: FilePath) -> None:
    assert KStorePath is not None and KStorePath in KCorpusStores
    StorePath = KCorpusStores[KStorePath]
    assert StorePath.is_dir()
    Revision = RunProcess(
        ["git", "rev-parse", "HEAD"],
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()
    SourceRoot = TmpPath / "Source"
    StageSource(KRepoRoot, SourceRoot, Revision)
    OutputPath = TmpPath / "Run"
    ScriptPath = (
        KRepoRoot / "re/acceptance/ProgrammeRecovery20261205/RunProgrammeProof.py"
    )
    Result = RunProcess(
        [
            PythonBinary,
            "-B",
            str(ScriptPath),
            str(SourceRoot),
            str(StorePath),
            str(OutputPath),
            Revision,
        ],
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=False,
        timeout=900,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
    Receipt = DecodeJson((OutputPath / "Receipt.json").read_text(encoding="utf-8"))
    assert Receipt["before"] == Receipt["after"]
    assert Receipt["native_jobs_enqueued"] == 0
    assert Receipt["phases"]["cold"]["issues"] == Receipt["phases"]["warm"]["issues"]
    assert Receipt["phases"]["checkpoint_corrupt_refusal"]["published_artifacts"] == 0
    assert Receipt["phases"]["checkpoint_missing_refusal"]["published_artifacts"] == 0
    assert Receipt["phases"]["checkpoint_mismatch_refusal"]["published_artifacts"] == 0
