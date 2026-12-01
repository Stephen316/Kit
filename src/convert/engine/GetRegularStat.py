from collections.abc import Callable
from os import fstat as StatHandle, stat_result as StatResult
from pathlib import Path as FilePath
from stat import S_ISREG as IsRegular
from typing import cast as CastValue


# standard wrappers and open streams can expose descriptors without sharing an io base class
def GetFileStat(Value: object) -> StatResult | None:
    GetDescriptor: object = getattr(Value, "fileno", None)
    if not callable(GetDescriptor):
        return None
    Descriptor = CastValue(Callable[[], object], GetDescriptor)()
    return StatHandle(Descriptor) if type(Descriptor) is int else None


# only a known regular file identity can establish that independent inputs share storage
def GetRegularStat(Value: object) -> StatResult | None:
    try:
        Status = (
            FilePath(Value).expanduser().stat()
            if isinstance(Value, (str, FilePath))
            else GetFileStat(Value)
        )
    except (OSError, ValueError, RuntimeError, TypeError, OverflowError):
        return None
    if Status is None or not Status.st_ino or not IsRegular(Status.st_mode):
        return None
    return Status
