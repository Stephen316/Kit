from os.path import samestat as SameStat
from pathlib import Path as FilePath

from convert.adapters.base.ContractTypes import KSourceType, KTargetType
from convert.engine.GetRegularStat import GetRegularStat


# conversion must protect the live input without changing filenames used for adapter selection
def CheckInputAlias(Source: KSourceType, Target: KTargetType) -> None:
    if isinstance(Source, (str, FilePath)) and isinstance(Target, (str, FilePath)):
        SourcePath = FilePath(Source).expanduser()
        TargetPath = FilePath(Target).expanduser()
        if SourcePath.resolve() == TargetPath.resolve():
            raise ValueError("Source and destination must be different files")
    elif Source is Target:
        raise ValueError("Source and destination must be different streams")
    InputStat = GetRegularStat(Source)
    if InputStat is None:
        return
    OutputStat = GetRegularStat(Target)
    if OutputStat is not None and SameStat(InputStat, OutputStat):
        raise ValueError("Source and destination must be different files")
