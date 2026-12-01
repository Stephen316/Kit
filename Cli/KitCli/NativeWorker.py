# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Parashell, Odin Glynn-Martin
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from json import loads as LoadJson
from pathlib import Path as FilePath
from runpy import run_path as RunScript
import sys as System


# authenticated ssh sessions need a bounded entry point into their explicitly selected research checkout
def NativeWorker() -> None:
    Content = System.stdin.buffer.read(256 * 1024 * 1024 + 1)
    if len(Content) > 256 * 1024 * 1024:
        raise ValueError("Native verification request exceeds 256 MiB")
    Request = LoadJson(Content)
    RootPath = FilePath(Request["root"]).expanduser()
    if not RootPath.is_absolute():
        raise ValueError("Native verification checkout must be absolute")
    RootPath = RootPath.resolve(strict=True)
    ScriptPath = RootPath / "re/automation/NativeAcceptance/RemoteWorker.py"
    if not (RootPath / ".git").exists() or not ScriptPath.resolve().is_relative_to(
        RootPath
    ):
        raise ValueError("Native verification requires a trusted research checkout")
    System.path[:0] = [str(RootPath / "src"), str(RootPath / "re/automation")]
    Namespace = RunScript(str(ScriptPath))
    Namespace["RunRemote"](Request)


if __name__ == "__main__":
    NativeWorker()
