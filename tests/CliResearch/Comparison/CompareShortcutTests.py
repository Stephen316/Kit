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

from tests.CliResearch.Comparison.CompareFolders import CompareFolders


# the short comparison command must preserve actual semantic outcomes and leave both source folders untouched
@TestMark.parametrize("IsEqual", (True, False))
@TestMark.parametrize("HasReceipts", (True, False))
def CheckFolderPair(TmpPath: FilePath, IsEqual: bool, HasReceipts: bool) -> None:
    First, Second = CompareFolders(TmpPath)
    if IsEqual:
        _ = (Second / "Part.json").write_bytes((First / "Part.json").read_bytes())
    if HasReceipts:
        for Folder in (First, Second):
            _ = (Folder / "Part.json").rename(Folder / "document.json")
            _ = (Folder / "receipt.json").write_text(
                '{"receipt":true}', encoding="utf-8"
            )
    Before = {
        Entry: Entry.read_bytes()
        for Folder in (First, Second)
        for Entry in Folder.iterdir()
    }
    Reply = RunProcess(
        (KPythonPath, "-m", "KitCli", "compare", str(First), str(Second)),
        cwd=TmpPath,
        env={**KEnvironment, "HOME": str(TmpPath), "USERPROFILE": str(TmpPath)},
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert Reply.returncode == (0 if IsEqual else 2), Reply.stderr
    Outcome = LoadJson(Reply.stdout)
    OutputPath = FilePath(Outcome["output"])
    assert OutputPath.is_relative_to(TmpPath / ".kit/Comparisons")
    Summary = LoadJson((OutputPath / "summary.json").read_bytes())
    assert Summary["pair_count"] == 1
    assert Summary["native_acceptance"] == "not_established"
    assert Summary["geometry_units"] == {"left": "mm", "right": "mm"}
    assert Before == {Entry: Entry.read_bytes() for Entry in Before}


# input errors must retain the comparator failure status instead of being mistaken for differences
def CheckMissing(TmpPath: FilePath) -> None:
    Reply = RunProcess(
        (
            KPythonPath,
            "-m",
            "KitCli",
            "compare",
            str(TmpPath / "missing"),
            str(TmpPath),
        ),
        cwd=TmpPath,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert Reply.returncode == 1
