import os as OsTools
import subprocess as ProcessTools
from pathlib import Path


# actual git patches exercise native location mapping across additions deletions and distant hunks
def MakeFixture(TempPath: Path, CaseName: str) -> dict[str, object]:
    BeforeText = "".join(f"Value{Index} = {Index}\n" for Index in range(1, 31))
    AfterText = BeforeText.replace("Value2 = 2", "Value2 = 3").replace(
        "Value28 = 28", "Value28 = 29"
    )
    BeforePath = TempPath / "Before.py"
    AfterPath = TempPath / "After.py"
    WriteCount = BeforePath.write_text(BeforeText)
    assert WriteCount == len(BeforeText)
    WriteCount = AfterPath.write_text(AfterText)
    assert WriteCount == len(AfterText)
    Arguments = [
        "git",
        "diff",
        "--no-index",
        "--no-ext-diff",
        "--no-textconv",
        "--unified=3",
    ]
    Arguments.extend(
        [
            OsTools.devnull if CaseName == "added" else str(BeforePath),
            OsTools.devnull if CaseName == "removed" else str(AfterPath),
        ]
    )
    Result = ProcessTools.run(
        Arguments, capture_output=True, text=True, check=False, timeout=20
    )
    assert Result.returncode == 1, Result.stderr
    PatchText = Result.stdout[Result.stdout.index("@@") :]
    if CaseName == "truncated":
        PatchText = PatchText[: PatchText.rfind("\n")].rsplit("\n", 1)[0]
    return {
        "filename": "Source.py",
        "status": (
            CaseName if CaseName in ("added", "removed", "renamed") else "modified"
        ),
        "patch": PatchText if CaseName != "missing" else None,
    }
