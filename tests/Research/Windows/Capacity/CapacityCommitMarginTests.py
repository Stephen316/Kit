# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from os import environ as ProcessEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonBinary, platform as HostPlatform

from pytest import mark as MarkTests

# source owned subprocess imports test the actual windows job and capacity boundary
KRepoRoot = FilePath(__file__).resolve().parents[4]


# real processes prove private commit denial fallback and owned pressure cleanup
@MarkTests.skipif(HostPlatform != "win32", reason="Windows job memory limits")
@MarkTests.parametrize("ModeValue", ("Learn", "Default", "Pressure", "Retry"))
def CheckCommit(ModeValue: str) -> None:
    Result = RunProcess(
        [
            PythonBinary,
            "-B",
            "-m",
            "CaptureTools.Catalogue.SolidWorks.CatalogueCommitProbe",
            ModeValue,
        ],
        cwd=KRepoRoot,
        env={**ProcessEnv, "PYTHONPATH": str(KRepoRoot / "re/automation")},
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
