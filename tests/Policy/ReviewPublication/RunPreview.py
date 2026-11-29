import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path
from typing import cast


# the production preview process must build the publication without network access or account credentials
def RunPreview(
    RootPath: Path,
    TempPath: Path,
    Context: dict[str, object],
    Report: dict[str, object],
    Source: dict[str, object],
) -> dict[str, object]:
    InputPaths: list[str] = []
    for FileName, Value in (
        ("Context.json", Context),
        ("Report.json", Report),
        ("Files.json", [Source]),
    ):
        FilePath = TempPath / FileName
        WriteCount = FilePath.write_text(JsonTools.dumps(Value))
        assert WriteCount > 0
        InputPaths.append(str(FilePath))
    Result = ProcessTools.run(
        [SysTools.executable, "-m", "Publication.BuildReview", *InputPaths],
        cwd=TempPath,
        env={
            "PYTHONPATH": str(RootPath / ".github/scripts/Review"),
            "PATH": OsTools.environ.get("PATH", OsTools.defpath),
            **(
                {"SYSTEMROOT": OsTools.environ["SYSTEMROOT"]}
                if "SYSTEMROOT" in OsTools.environ
                else {}
            ),
        },
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )
    return cast(dict[str, object], JsonTools.loads(Result.stdout))
