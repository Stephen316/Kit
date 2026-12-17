# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as EncodeJson
from pathlib import Path as FilePath
from subprocess import CompletedProcess as ChildResult, run as RunProcess
from sys import executable as PythonExe

from tests.Research.SupervisorClient import KRepoRoot


# challenge admission must reach the real compiler through a process without starting the native capture worker
def RunProgress(TmpPath: FilePath, CaseValue: object) -> ChildResult[str]:
    InputPath = TmpPath / "Request.json"
    _ = InputPath.write_text(
        EncodeJson(
            {
                "case": CaseValue,
                "discriminator": "independent switch",
                "snapshot": "0" * 64,
            }
        ),
        encoding="utf-8",
    )
    return RunProcess(
        [
            PythonExe,
            "-I",
            "-B",
            str(KRepoRoot / "re/automation/InferenceGrid/Authoring/ProgressCapture.py"),
            "--prepare-only",
            str(InputPath),
        ],
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
