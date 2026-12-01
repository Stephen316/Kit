from pathlib import Path as FilePath
from stat import S_ISDIR as IsDirMode


# bundle overwrite must preserve directories and files that conflict with an output of another type
def CheckOutputKind(
    SourcePath: FilePath, FoundPath: FilePath, TargetPath: FilePath
) -> None:
    SourceIsDir = IsDirMode(SourcePath.lstat().st_mode)
    FoundIsDir = IsDirMode(FoundPath.lstat().st_mode)
    if FoundIsDir and not SourceIsDir:
        raise IsADirectoryError(
            f"Bundle output file conflicts with an existing directory: {TargetPath}"
        )
    if SourceIsDir and not FoundIsDir:
        raise NotADirectoryError(
            f"Bundle output directory conflicts with an existing file: {TargetPath}"
        )
