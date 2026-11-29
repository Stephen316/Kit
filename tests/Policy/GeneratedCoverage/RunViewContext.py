import json as JsonTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path


# pressure scenarios must exercise the production cli with real revisions rather than replace its source readers
def RunViewContext(
    TempPath: Path,
    Revision: str,
    HeadSha: str,
    EnvState: dict[str, str],
    BodyText: str,
) -> str:
    RootPath = Path(__file__).resolve().parents[3]
    FileNames = ProcessTools.run(
        ["git", "diff", "--name-only", Revision, HeadSha],
        cwd=TempPath,
        env=EnvState,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    Settings = JsonTools.loads(
        (RootPath / ".agents/skills/standard-pr-practice/ReviewBot.json").read_text()
    )["AccountReview"]
    Settings["PolicyRevision"] = Revision
    RequestPath = TempPath / "Request.json"
    WriteCount = RequestPath.write_text(
        JsonTools.dumps(
            {
                "Evidence": {
                    "head_sha": HeadSha,
                    "base_sha": Revision,
                    "merge_base_sha": Revision,
                },
                "PullData": {
                    "title": "View pressure process",
                    "body": BodyText,
                    "changed_files": len(FileNames),
                },
                "FileList": [
                    {"filename": FileName, "status": "modified"}
                    for FileName in FileNames
                ],
                "Settings": Settings,
            }
        )
    )
    assert WriteCount > 0
    return ProcessTools.run(
        [
            SysTools.executable,
            str(RootPath / ".github/scripts/Review/BuildContext.py"),
            str(RequestPath),
        ],
        cwd=TempPath,
        env=EnvState,
        capture_output=True,
        text=True,
        check=True,
        timeout=180,
    ).stdout
