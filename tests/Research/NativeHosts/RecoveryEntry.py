# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import dumps as DumpJson
from os import _exit as ExitProcess
from pathlib import Path as FilePath
from runpy import run_path as RunScript
from sys import argv as KArguments, path as KImportPaths


# process restarts must exercise durable state and actual operating system lock release
def RunRecovery() -> None:
    RootPath = FilePath(KArguments[1])
    KImportPaths.insert(0, str(RootPath / "re/automation"))
    Store = RunScript(str(RootPath / "re/automation/NativeAcceptance/RemoteStore.py"))
    Request = {"run_id": "a" * 64, "revision": "b" * 40, "application": "solidworks"}
    with Store["StoredRun"](Request) as (Directory, IsRecorded):
        if KArguments[2] == "interrupt":
            ExitProcess(7)
        if not IsRecorded:
            _ = (Directory / "Report.json").write_text(
                DumpJson({"status": "api_unavailable"}), encoding="utf-8"
            )
            Store["RecordRun"](Directory)
        print(DumpJson({"recorded": IsRecorded, "directory": str(Directory)}))


if __name__ == "__main__":
    RunRecovery()
