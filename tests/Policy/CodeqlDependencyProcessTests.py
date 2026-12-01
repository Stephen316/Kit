from typing import cast

import json as JsonTools
import os as OsTools
import shutil as FileTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path

import pytest as Pytest


# real classifier execution must retain security and first party gates despite an allowed dependency diagnostic
@Pytest.mark.parametrize(
    "CaseName",
    (
        "dependency",
        "extension",
        "first-party",
        "security",
        "security-tag",
        "stale",
        "missing-map",
        "unknown-rule",
        "unmapped",
        "stale-lock",
    ),
)
def CheckClassifier(TmpPath: Path, CaseName: str) -> None:
    RootPath = PrepareRoot(TmpPath)
    Bundle = TmpPath / "Documentation/Planning/Generated/Board.js"
    Lines = Bundle.read_text().splitlines()
    Needle = (
        "var data = window.KitPlanning"
        if CaseName == "first-party"
        else "null !== pingedLanes"
    )
    LineValue = next(
        Index for Index, TextValue in enumerate(Lines, 1) if Needle in TextValue
    )
    if CaseName == "unmapped":
        LineValue = 1
    RuleInfo = (
        "js/code-injection"
        if CaseName == "security"
        else (
            "js/unknown-quality"
            if CaseName == "unknown-rule"
            else "js/redundant-operation"
        )
    )
    Sarif: dict[str, object] = {
        "runs": [
            {
                "tool": {
                    "driver": {
                        "rules": [
                            {
                                "id": RuleInfo,
                                "properties": {
                                    "tags": (
                                        ["security"]
                                        if CaseName == "security-tag"
                                        else []
                                    )
                                },
                            }
                        ]
                    }
                },
                "results": [
                    {
                        "ruleId": RuleInfo,
                        "level": "warning",
                        "message": {"text": "Retained process fixture"},
                        "locations": [
                            {
                                "physicalLocation": {
                                    "artifactLocation": {
                                        "uri": "Documentation/Planning/Generated/Board.js"
                                    },
                                    "region": {
                                        "startLine": LineValue,
                                        "endLine": LineValue,
                                    },
                                }
                            }
                        ],
                    }
                ],
            }
        ]
    }
    if CaseName == "extension":
        AddExtension(Sarif)
    (TmpPath / "CodeqlResults").mkdir()
    _ = (TmpPath / "CodeqlResults/Result.sarif").write_text(JsonTools.dumps(Sarif))
    if CaseName == "stale-lock":
        LockPath = TmpPath / "re/automation/Planning/Board/package-lock.json"
        _ = LockPath.write_text(LockPath.read_text() + "\n")
    if CaseName == "stale":
        _ = Bundle.write_text(Bundle.read_text() + "\n")
    if CaseName == "missing-map":
        (TmpPath / "Documentation/Planning/Generated/BoardSourceMap.json").unlink()
    Result = ProcessTools.run(
        [SysTools.executable, "-m", "tools.Security.Codeql.CheckFindings"],
        cwd=TmpPath,
        env={**OsTools.environ, "PYTHONPATH": str(RootPath)},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert (Result.returncode == 0) is (CaseName in ("dependency", "extension")), (
        Result.stdout + Result.stderr
    )
    if CaseName in ("stale", "missing-map", "stale-lock"):
        assert not (TmpPath / "CodeqlClassification.json").exists()
        return
    VerifyRecords(TmpPath, CaseName, Sarif)


# fixture copies bind the classifier subprocess to the exact committed bundle inputs
def PrepareRoot(TmpPath: Path) -> Path:
    RootPath = Path(__file__).resolve().parents[2]
    Manifest = JsonTools.loads(
        (RootPath / "Documentation/Planning/BundleManifest.json").read_text()
    )
    for FileName in ["Documentation/Planning/BundleManifest.json", *Manifest]:
        Target = TmpPath / str(FileName)
        Target.parent.mkdir(parents=True, exist_ok=True)
        _ = FileTools.copyfile(RootPath / FileName, Target)
    return RootPath


# real codeql stores its rule metadata in extension components rather than the primary driver
def AddExtension(Sarif: dict[str, object]) -> None:
    RunInfo = cast(list[dict[str, object]], Sarif["runs"])[0]
    ToolInfo = cast(dict[str, object], RunInfo["tool"])
    Driver = cast(dict[str, object], ToolInfo["driver"])
    ToolInfo["extensions"] = [{"name": "fixture queries", "rules": Driver["rules"]}]
    Driver["rules"] = []
    Result = cast(list[dict[str, object]], RunInfo["results"])[0]
    Result["rule"] = {"id": Result["ruleId"], "toolComponent": {"index": 0}}


# receipts must preserve the complete original finding while separating the native gate result
def VerifyRecords(TmpPath: Path, CaseName: str, Sarif: dict[str, object]) -> None:
    Records = JsonTools.loads((TmpPath / "CodeqlClassification.json").read_text())
    assert Records[0]["classification"] == (
        "advisory" if CaseName in ("dependency", "extension") else "blocking"
    )
    assert (
        Records[0]["result"]
        == cast(
            list[object], cast(list[dict[str, object]], Sarif["runs"])[0]["results"]
        )[0]
    )
    assert (
        JsonTools.loads((TmpPath / "CodeqlResults/Result.sarif").read_text()) == Sarif
    )
