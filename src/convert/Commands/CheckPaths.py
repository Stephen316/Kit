from pathlib import Path as FilePath

from convert.engine.CheckInputAlias import CheckInputAlias


# conversion and inspection must preserve source files and bound input resource use
def CheckPaths(Source: FilePath, Destination: FilePath | None) -> None:
    if not Source.is_file():
        raise ValueError("Source must be an existing regular file")
    if Source.stat().st_size > 256 * 1024 * 1024:
        raise ValueError(
            "CLI source size exceeds the 256 MiB limit; use the SDK for larger inputs"
        )
    if Destination is not None:
        CheckInputAlias(Source, Destination)
