# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from pathlib import Path as FilePath
from subprocess import run as RunProcess


# baseline source reads must bypass export omissions without changing shared repository attributes
def ReadSdkBlobs(RepoRoot: FilePath, Revision: str) -> dict[str, bytes]:
    TreeBytes = RunProcess(
        [
            "git",
            "ls-tree",
            "-r",
            "-z",
            Revision,
            "--",
            "src",
            "re/automation",
            "pyproject.toml",
            "uv.lock",
        ],
        cwd=RepoRoot,
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout
    Entries: list[tuple[str, str]] = []
    for RecordBytes in TreeBytes.split(b"\0"):
        if RecordBytes:
            HeaderBytes, PathBytes = RecordBytes.split(b"\t", 1)
            ModeValue, KindValue, ObjectPin = HeaderBytes.decode("ascii").split()
            assert ModeValue in {"100644", "100755"} and KindValue == "blob"
            Entries.append((PathBytes.decode("utf-8"), ObjectPin))
    Requests = b"".join(
        (Revision + ":" + PathText + "\n").encode("utf-8") for PathText, _ in Entries
    )
    BlobBytes = RunProcess(
        ["git", "cat-file", "--batch"],
        cwd=RepoRoot,
        input=Requests,
        capture_output=True,
        check=True,
        timeout=60,
    ).stdout
    Offset = 0
    Result: dict[str, bytes] = {}
    for PathText, ObjectPin in Entries:
        HeaderEnd = BlobBytes.index(b"\n", Offset)
        ReadPin, ReadKind, ReadSize = (
            BlobBytes[Offset:HeaderEnd].decode("ascii").split()
        )
        assert ReadPin == ObjectPin and ReadKind == "blob"
        ValueEnd = HeaderEnd + 1 + int(ReadSize)
        assert BlobBytes[ValueEnd : ValueEnd + 1] == b"\n"
        Result[PathText] = BlobBytes[HeaderEnd + 1 : ValueEnd]
        Offset = ValueEnd + 1
    assert Offset == len(BlobBytes)
    return Result
