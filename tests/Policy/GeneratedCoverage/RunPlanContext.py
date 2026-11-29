import json as JsonTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path


# production subprocesses must consume actual pinned git blobs instead of replaced budget helpers
def RunPlanContext(
    WorkPath: Path, Request: dict[str, object], EnvState: dict[str, str]
) -> str:
    RootPath = Path(__file__).resolve().parents[3]
    InputPath = WorkPath / "BudgetRequest.json"
    _ = InputPath.write_text(JsonTools.dumps(Request), encoding="utf-8")
    Result = ProcessTools.run(
        [
            SysTools.executable,
            str(RootPath / ".github/scripts/Review/BuildContext.py"),
            str(InputPath),
        ],
        cwd=WorkPath,
        env=EnvState,
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    assert Result.returncode == 0, Result.stderr
    return Result.stdout.strip()
