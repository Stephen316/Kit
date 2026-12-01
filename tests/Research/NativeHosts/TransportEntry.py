# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from pathlib import Path as FilePath
from runpy import run_path as RunScript
from sys import argv as KArguments, path as KImportPaths


# process coverage runs the research client through an actual child transport with bounded evidence
def RunTransport() -> None:
    RootPath = FilePath(KArguments[1])
    KImportPaths.insert(0, str(RootPath / "re/automation"))
    Namespace = RunScript(
        str(RootPath / "re/automation/NativeAcceptance/RemoteBatch.py")
    )
    Reply = Namespace["RemoteBatch"](
        RootPath, "solidworks", [], FilePath(KArguments[2])
    )
    assert Reply is not None


if __name__ == "__main__":
    RunTransport()
