# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from json import dumps as EncodeJson
from pathlib import Path as FilePath
from shutil import copy2 as CopySource
from subprocess import run as RunProcess


# private source copies keep fault injection away from retained native evidence and adopted checkouts
def StageSource(RepoRoot: FilePath, TargetRoot: FilePath, SourceRev: str) -> None:
    Listed = RunProcess(
        [
            "git",
            "ls-files",
            "-z",
            "--",
            "src",
            "re/automation",
            "re/solidworks/examples/.SLDPRT/example.SLDPRT",
            "pyproject.toml",
            "uv.lock",
        ],
        cwd=RepoRoot,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    TargetRoot.mkdir()
    for Relative in Listed.stdout.split("\0"):
        if Relative:
            SourcePath = RepoRoot / Relative
            TargetPath = TargetRoot / Relative
            assert SourcePath.is_file() and not SourcePath.is_symlink()
            assert SourcePath.resolve().is_relative_to(RepoRoot.resolve())
            TargetPath.parent.mkdir(parents=True, exist_ok=True)
            _ = CopySource(SourcePath, TargetPath)
    _ = (TargetRoot / ".PrivateFailureCacheProof.json").write_text(
        EncodeJson({"root": str(TargetRoot.resolve()), "revision": SourceRev}),
        encoding="utf-8",
    )
