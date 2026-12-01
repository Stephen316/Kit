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


# separate native worker processes must recover saved results and refuse abandoned partial work
@TestMark.parametrize("IsInterrupted", (False, True))
def CheckRecovery(TmpPath: FilePath, IsInterrupted: bool) -> None:
    RootPath = FilePath(__file__).resolve().parents[3]
    ScriptPath = FilePath(__file__).with_name("RecoveryEntry.py")
    Environment = {**KEnvironment, "HOME": str(TmpPath), "USERPROFILE": str(TmpPath)}
    First = RunProcess(
        (
            KPythonPath,
            str(ScriptPath),
            str(RootPath),
            "interrupt" if IsInterrupted else "record",
        ),
        env=Environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert First.returncode == (7 if IsInterrupted else 0), First.stderr
    Second = RunProcess(
        (KPythonPath, str(ScriptPath), str(RootPath), "retry"),
        env=Environment,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert Second.returncode == (1 if IsInterrupted else 0), Second.stderr
    if IsInterrupted:
        assert "owner recovery" in Second.stderr
    else:
        assert LoadJson(Second.stdout)["recorded"] is True
        assert (
            LoadJson(First.stdout)["directory"] == LoadJson(Second.stdout)["directory"]
        )
