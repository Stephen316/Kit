import subprocess as ProcessTools
from pathlib import Path


# exact changed paths retain ordinary source and generated patch ordering at the real collector boundary
def MakePlanRequest(
    WorkPath: Path, BeforeSha: str, HeadValue: str, EnvState: dict[str, str]
) -> dict[str, object]:
    Names = ProcessTools.run(
        ["git", "diff", "--name-only", BeforeSha, HeadValue],
        cwd=WorkPath,
        env=EnvState,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    return {
        "Evidence": {
            "head_sha": HeadValue,
            "base_sha": BeforeSha,
            "merge_base_sha": BeforeSha,
        },
        "PullData": {
            "title": "Generated receipt budget boundary",
            "body": "",
            "changed_files": len(Names),
        },
        "FileList": [
            {"filename": NameText, "status": "modified", "patch": "p" * 40000}
            for NameText in Names
        ],
        "Settings": {
            "Model": "process-only",
            "ReasoningEffort": "medium",
            "PolicyRevision": BeforeSha,
        },
    }
