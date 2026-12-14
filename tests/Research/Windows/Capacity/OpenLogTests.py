# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from os import environ as ProcessEnv
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as PythonBinary, platform as HostPlatform

from pytest import mark as MarkTests

from tests.Research.Inference.Authoring.SolidWorks.NativeInterop import LoadInterop

# subprocess imports bind the process proof to the exact checkout under verification
KRepoRoot = FilePath(__file__).resolve().parents[4]


# real concurrent writers must conserve complete telemetry without hiding file access failures
@MarkTests.skipif(
    HostPlatform != "win32", reason="Windows process and named mutex boundary"
)
def CheckOpenLog() -> None:
    NativePaths = LoadInterop()
    assert all(NativePath.is_file() for NativePath in NativePaths)
    Result = RunProcess(
        [
            PythonBinary,
            "-B",
            "-m",
            "CaptureTools.Catalogue.SolidWorks.Telemetry.OpenLogProbe",
        ],
        cwd=KRepoRoot,
        env={**ProcessEnv, "PYTHONPATH": str(KRepoRoot / "re/automation")},
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert Result.returncode == 0, Result.stdout + Result.stderr
