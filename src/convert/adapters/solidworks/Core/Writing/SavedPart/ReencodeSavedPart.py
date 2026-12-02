from hashlib import sha256 as HashData
from pathlib import Path as FilePath
from tempfile import TemporaryDirectory as TempDirectory

from convert.adapters.solidworks.Container.Format import KPartSuffix
from convert.adapters.solidworks.Core.Writing.SavedPart.BuildSavedReencode import (
    BuildSavedPart,
)
from convert.adapters.Staging.PathStaging import HasPath, PublishOutput


# the saved source codec accepts two distinct part files and publishes only fully verified bytes
def RecodeSavedPart(SourcePath: FilePath, TargetPath: FilePath) -> str:
    if (
        SourcePath.suffix.casefold() != KPartSuffix
        or TargetPath.suffix.casefold() != KPartSuffix
    ):
        raise ValueError("the saved SOLIDWORKS codec requires .sldprt paths")
    if HasPath(TargetPath):
        raise FileExistsError(TargetPath)
    OutputData = BuildSavedPart(SourcePath.read_bytes())
    with TempDirectory(prefix=".kit-saved-part-", dir=TargetPath.parent) as TempPath:
        StagedPath = FilePath(TempPath) / TargetPath.name
        _ = StagedPath.write_bytes(OutputData)
        PublishOutput(StagedPath, TargetPath, Overwrite=False)
    return HashData(OutputData).hexdigest()


# the adapter package exposes the native saved source codec under its documented public name
ReencodeSavedPart = RecodeSavedPart
