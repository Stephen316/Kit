import subprocess as ProcessTools
from pathlib import Path

from tests.Policy.GeneratedCoverage.CommitPlan import CommitPlan
from tests.Policy.GeneratedCoverage.CopyPlan import CopyPlan


# catalogue growth must not turn a valid reconstruction fixture into an unrelated oversized source refusal
def SeedRevision(
    RootPath: Path, TempPath: Path, Revision: str, EnvState: dict[str, str]
) -> str:
    FileNames = CopyPlan(RootPath, TempPath, "baseline", EnvState)
    ProcessInfo = ProcessTools.run(
        ["git", "add", "--", *FileNames],
        cwd=TempPath,
        env=EnvState,
        capture_output=True,
        check=False,
    )
    assert ProcessInfo.returncode == 0, ProcessInfo.stderr
    return CommitPlan(TempPath, Revision, EnvState)
