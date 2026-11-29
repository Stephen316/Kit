import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest as Pytest


# production admission must reject escaping output channels before writing any runner command
@Pytest.mark.parametrize(
    "CaseName",
    (
        "inside",
        "outside",
        "traversal",
        "symlink",
        "hostile",
        "symlinkparent",
        "parentescape",
    ),
)
def CheckChannels(CaseName: str) -> None:
    RootPath = Path(__file__).resolve().parents[3]
    with (
        TemporaryDirectory(dir=RootPath) as InsideName,
        TemporaryDirectory() as OutsideName,
    ):
        InsidePath = Path(InsideName)
        EventPath = InsidePath / "Event.json"
        _ = EventPath.write_text("{}")
        OutputPath = InsidePath / "Output.txt"
        if CaseName in ("outside", "hostile"):
            OutputPath = Path(OutsideName) / "Output.txt"
        if CaseName == "traversal":
            OutputPath = (
                InsidePath
                / OsTools.path.relpath(OutsideName, InsideName)
                / "Output.txt"
            )
        if CaseName == "symlink":
            (InsidePath / "Linked").symlink_to(OutsideName, target_is_directory=True)
            OutputPath = InsidePath / "Linked" / "Output.txt"
        if CaseName in ("symlinkparent", "parentescape"):
            TargetPath = (
                InsidePath / "Nested"
                if CaseName == "symlinkparent"
                else Path(OutsideName)
            )
            (TargetPath / "Leaf").mkdir(parents=True)
            (InsidePath / "Linked").symlink_to(
                TargetPath / "Leaf", target_is_directory=True
            )
            OutputPath = InsidePath / "Linked" / ".." / "Output.txt"
        Result = ProcessTools.run(
            [SysTools.executable, str(RootPath / ".github/scripts/Review/Admit.py")],
            cwd=RootPath,
            env={
                **{
                    FieldName: Value
                    for FieldName, Value in OsTools.environ.items()
                    if FieldName not in ("REVIEW_EVENT_NAME", "REVIEW_EVENT_PATH")
                },
                "GITHUB_EVENT_NAME": "schedule",
                "GITHUB_EVENT_PATH": str(EventPath),
                "GITHUB_OUTPUT": str(OutputPath),
                "RUNNER_TEMP": "/" if CaseName == "hostile" else InsideName,
            },
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
        assert (Result.returncode == 0) == (
            CaseName in ("inside", "symlinkparent")
        ), Result.stderr
        assert OutputPath.exists() == (CaseName in ("inside", "symlinkparent"))
        if CaseName == "symlinkparent":
            assert not (InsidePath / "Output.txt").exists()
