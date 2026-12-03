from pathlib import Path as FilePath
from sys import argv as ArgValues

from convert import convert as ConvertFile


# fixed fixture names keep the process launcher inside its selected test directory
def RunAttrSdk(FormatId: str) -> None:
    if FormatId not in ("fusion.f3d", "interchange.json"):
        raise ValueError("Unsupported source-attribute fixture format")
    _ = ConvertFile(
        FilePath("design.json"),
        FilePath("design.f3d" if FormatId == "fusion.f3d" else "converted.json"),
        source_format="interchange.json",
        destination_format=FormatId,
        overwrite=True,
        allow_carrier=False,
    )


if __name__ == "__main__":
    if len(ArgValues) != 2:
        raise ValueError("Source-attribute fixture requires exactly one format")
    RunAttrSdk(ArgValues[1])
