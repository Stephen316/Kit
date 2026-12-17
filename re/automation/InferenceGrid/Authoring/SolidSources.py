# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from hashlib import sha256
from pathlib import Path
from re import fullmatch

from Corpus import git
from InferenceGrid.Authoring.NativeSources import SolidSourceSet


# source receipts must identify every reviewed native dependency at the scheduled immutable revision
def ReadSolidPins(Revision, SourceRoot=None):
    if not isinstance(Revision, str) or fullmatch("[0-9a-f]{40}", Revision) is None:
        raise ValueError("SOLIDWORKS authoring requires an immutable source revision")
    SourceRoot = (
        Path(__file__).resolve().parents[4]
        if SourceRoot is None
        else Path(SourceRoot).resolve(strict=True)
    )
    Manifest = []
    Sources = SolidSourceSet(SourceRoot, Revision)
    if any("\n" in Relative or "\r" in Relative for Relative in Sources):
        raise ValueError("SOLIDWORKS source path contains a line break")
    Requests = b"".join((Revision + ":" + Relative + "\n").encode("utf-8") for Relative in Sources)
    Objects = git(SourceRoot, "cat-file", "--batch", input_data=Requests)
    Offset = 0
    for Relative in Sources:
        End = Objects.find(b"\n", Offset)
        if End < 0:
            raise ValueError("incomplete SOLIDWORKS source batch")
        Header = Objects[Offset:End].split(b" ")
        if len(Header) != 3 or fullmatch(b"[0-9a-f]{40}", Header[0]) is None or Header[1] != b"blob" or not Header[2].isdigit():
            raise ValueError("missing or invalid SOLIDWORKS source object")
        Size = int(Header[2])
        Offset = End + 1
        End = Offset + Size
        if End >= len(Objects) or Objects[End:End + 1] != b"\n":
            raise ValueError("truncated SOLIDWORKS source object")
        Pinned = Objects[Offset:End]
        Offset = End + 1
        SourcePath = SourceRoot / Relative
        if (
            not SourcePath.is_file()
            or SourcePath.is_symlink()
            or any(
                Parent.is_symlink()
                for Parent in SourcePath.parents
                if Parent.is_relative_to(SourceRoot)
            )
            or not SourcePath.resolve(strict=True).is_relative_to(SourceRoot)
        ):
            raise ValueError(
                "SOLIDWORKS authoring source is missing or escapes its checkout"
            )
        Content = SourcePath.read_bytes()
        if Content != Pinned:
            raise ValueError(
                "SOLIDWORKS authoring source differs from its scheduled revision"
            )
        Manifest.append(
            {
                "path": Relative,
                "sha256": sha256(Content).hexdigest(),
                "size_bytes": len(Content),
            }
        )
    if Offset != len(Objects):
        raise ValueError("unexpected SOLIDWORKS source batch output")
    return Manifest


# native startup must reject any dependency changed after the controller scheduled its recipe
def CheckSolidSrc(Revision, SourceRoot=None):
    ReadSolidPins(Revision, SourceRoot)
