import json as JsonTools
import os as OsTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path


# real git blobs expose context admission overhead without replacing production source readers
def CreateSources(TempPath: Path) -> str:
    _ = ProcessTools.run(
        ["git", "init", "--quiet"], cwd=TempPath, check=True, timeout=20
    )
    for FileName in (
        "AGENTS.md",
        "Roadmap.md",
        ".agents/skills/standard-pr-practice/SKILL.md",
        "Documentation/Planning/Generated/Tasks.md",
        "Documentation/Planning/Generated/Deliveries.md",
        "Documentation/Reference/Operations/CadSuccessCriteria.md",
        "AlphaData.txt",
        "BetaData.txt",
    ):
        SourcePath = TempPath / FileName
        SourcePath.parent.mkdir(parents=True, exist_ok=True)
        WriteCount = SourcePath.write_text(
            "x" * 145000 if FileName.endswith(".txt") else "Policy fixture\n"
        )
        assert WriteCount > 0
    _ = ProcessTools.run(["git", "add", "--all"], cwd=TempPath, check=True, timeout=20)
    TreeName = ProcessTools.run(
        ["git", "write-tree"],
        cwd=TempPath,
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    ).stdout.strip()
    return ProcessTools.run(
        [
            "git",
            "-c",
            "user.name=Context process",
            "-c",
            "user.email=context@example.invalid",
            "commit-tree",
            TreeName,
        ],
        cwd=TempPath,
        input="context budget process\n",
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    ).stdout.strip()


# both boundary requests must execute the maintained context cli in its own real git repository
def RunContext(TempPath: Path, Revision: str, BodyText: str) -> str:
    RequestPath = TempPath / "Request.json"
    WriteCount = RequestPath.write_text(
        JsonTools.dumps(
            {
                "Evidence": {
                    "head_sha": Revision,
                    "base_sha": Revision,
                    "merge_base_sha": Revision,
                },
                "PullData": {
                    "title": "Context budget process",
                    "body": BodyText,
                    "changed_files": 2,
                },
                "FileList": [
                    {"filename": FileName, "status": "modified"}
                    for FileName in ("AlphaData.txt", "BetaData.txt")
                ],
                "Settings": {
                    "Model": "context-process",
                    "ReasoningEffort": "medium",
                    "PolicyRevision": Revision,
                },
            }
        )
    )
    assert WriteCount > 0
    return ProcessTools.run(
        [
            SysTools.executable,
            str(
                Path(__file__).resolve().parents[2]
                / ".github/scripts/Review/BuildContext.py"
            ),
            str(RequestPath),
        ],
        cwd=TempPath,
        env={
            FieldName: FieldValue
            for FieldName, FieldValue in OsTools.environ.items()
            if not FieldName.startswith("GIT_")
        },
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    ).stdout.strip()


# fixed related context metadata must force source omission before the encoded input can exceed its limit
def CheckBudget(TmpPath: Path) -> None:
    Revision = CreateSources(TmpPath)
    Initial = JsonTools.loads(RunContext(TmpPath, Revision, ""))
    assert Initial["input_complete"] is True
    for Source in Initial["files"]:
        if isinstance(Source.get("target"), str) and Source["target"] == Source.get(
            "before"
        ):
            Source["target"] = None
            Source["target_matches_before"] = True
    Baseline = JsonTools.dumps(Initial)
    Result = RunContext(TmpPath, Revision, "x" * (900064 - len(Baseline.encode())))
    Context = JsonTools.loads(Result)
    assert len(Result.encode()) <= 900000
    assert Context["input_complete"] is False
    assert any("omitted" in Source for Source in Context["files"])
    assert "review_deadline" not in Context
