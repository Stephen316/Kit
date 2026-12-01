# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import loads as LoadJson
from os import environ as KEnvironment
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from pytest import mark as TestMark


# real catalogue startup must need neither a user preset nor explicit root and output flags
@TestMark.parametrize("FormatName", ("fusion", "solidworks"))
def CheckLocalRun(TmpPath: FilePath, FormatName: str) -> None:
    Environment = {**KEnvironment, "HOME": str(TmpPath), "USERPROFILE": str(TmpPath)}
    _ = Environment.pop("KIT_RUN_DEFAULTS", None)
    Reply = RunProcess(
        (KPythonPath, "-m", "KitCli", "run", FormatName, "--max-seconds", "1"),
        cwd=TmpPath,
        env=Environment,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert Reply.returncode == 2, Reply.stderr
    Outcome = LoadJson(Reply.stdout)
    assert Outcome["status"] == "coverage_incomplete"
    Result = FilePath(Outcome["result"])
    assert Result.is_file() and Result.is_relative_to(TmpPath / ".kit/Runs")
    assert LoadJson(Result.read_bytes())["features"].get(FormatName)


# explicit checkout selection must refuse missing tools rather than silently executing another checkout
def CheckBadRoot(TmpPath: FilePath) -> None:
    Reply = RunProcess(
        (KPythonPath, "-m", "KitCli", "run", "fusion"),
        cwd=TmpPath,
        env={
            **KEnvironment,
            "KIT_RESEARCH_CHECKOUT": str(TmpPath / "missing"),
            "HOME": str(TmpPath),
            "USERPROFILE": str(TmpPath),
        },
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Reply.returncode == 1
    assert "trusted Kit checkout" in Reply.stderr
    assert not (TmpPath / ".kit/Runs").exists()
