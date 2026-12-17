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
from sys import executable as PythonExe

from pytest import mark as CaseMark

from tests.Research.SupervisorClient import KRepoRoot


# serialized native evidence must retain plane semantics and every independent saved reopen witness
@CaseMark.parametrize(
    "FieldPath,ChangedValue",
    (
        ((), None),
        (("baseline", "reference", "origin_mm"), [0, 0, 16]),
        (("baseline", "reference", "normal"), [0, 1, 0]),
        (("baseline", "reference", "definition", "constraints"), [4]),
        (
            (
                "baseline",
                "reference",
                "definition",
                "references",
                0,
                "persistent_reference",
            ),
            "",
        ),
        (
            ("baseline", "reference", "definition", "references", 0, "origin_mm"),
            [0, 0, 1],
        ),
        (("baseline", "reference", "x_axis"), [0, 1, 0]),
        (("baseline", "parameter_bindings", 3, "full_name"), "offset_mm@SeedFeature"),
        (("edits", 0, "edited", "reference", "origin_mm"), [0, 0, 15]),
        (("reopened_files",), {}),
        (("fresh_reopen", "open_status", "warnings"), 1),
        (("variants", 0, "reading", "units_code"), 5),
    ),
)
def CheckRefReads(
    TmpPath: FilePath, FieldPath: tuple[str | int, ...], ChangedValue: object
) -> None:
    Payload = DecodeJson(
        (
            KRepoRoot / "re/automation/Acceptance/ReferenceCatalogue/OffsetFixture.json"
        ).read_bytes()
    )
    Target = Payload["observed"]
    for FieldName in FieldPath[:-1]:
        Target = Target[FieldName]
    if FieldPath:
        Target[FieldPath[-1]] = ChangedValue
    InputPath = TmpPath / "Readings.json"
    _ = InputPath.write_text(EncodeJson(Payload), encoding="utf-8")
    Process = RunProcess(
        [
            PythonExe,
            "-B",
            str(
                KRepoRoot
                / "re/automation/CaptureTools/Catalogue/SolidWorks/Reference/ReferenceProbe.py"
            ),
            str(InputPath),
        ],
        cwd=KRepoRoot,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if FieldPath:
        assert Process.returncode != 0, Process.stdout
        assert "ValueError" in Process.stderr
    else:
        assert Process.returncode == 0, Process.stderr
        Result = DecodeJson(Process.stdout)
        assert len(Result["archives"]) == 4
        assert Result["fixture_only"] is True and Result["native_executed"] is False
