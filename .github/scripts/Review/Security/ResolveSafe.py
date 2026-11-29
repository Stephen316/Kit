from os.path import realpath as CanonicalPath
from pathlib import Path


# only fully canonical paths inside trusted roots may end security taint tracking
def ResolveSafe(
    PathValue: str, RootPaths: tuple[Path, ...], IsStrict: bool = False
) -> Path:
    ResultPath = Path(CanonicalPath(PathValue, strict=IsStrict))
    if not any(ResultPath.is_relative_to(RootPath) for RootPath in RootPaths):
        raise ValueError("Review path escapes its fixed workspace roots")
    return ResultPath
