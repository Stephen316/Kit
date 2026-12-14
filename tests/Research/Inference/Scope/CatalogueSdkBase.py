# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256 as HashBytes
from json import dumps as EncodeJson
from pathlib import Path as FilePath

from tests.Research.Inference.Scope.CatalogueGitBlobs import ReadSdkBlobs

# accepted baseline bytes must come from pinned git objects rather than a mutable neighboring checkout
KBaselineRev = "024a053702ec3cbeb8a2f10a6baa28fef8f81148"


# source transport and sdk comparison must agree on every baseline byte before claiming a repair
def StageBaseline(
    RepoRoot: FilePath, TargetRoot: FilePath, *, Revision: str = KBaselineRev
) -> None:
    SourceFiles = ReadSdkBlobs(RepoRoot, Revision)
    TargetRoot.mkdir()
    SourcePins: dict[str, str] = {}
    for Relative, Content in SourceFiles.items():
        TargetPath = TargetRoot / Relative
        assert TargetPath.resolve().is_relative_to(TargetRoot.resolve())
        TargetPath.parent.mkdir(parents=True, exist_ok=True)
        assert TargetPath.write_bytes(Content) == len(Content)
        SourcePins[Relative] = HashBytes(Content).hexdigest()
    _ = (TargetRoot / ".SdkBaseline.json").write_text(
        EncodeJson(
            {
                "revision": Revision,
                "transport": "git tree and verified blobs",
                "files": SourcePins,
            }
        ),
        encoding="utf-8",
    )
