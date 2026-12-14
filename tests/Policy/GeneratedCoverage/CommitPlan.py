import subprocess as ProcessTools
from pathlib import Path


# isolated fixture revisions retain exact git identities without publishing branches or modifying the checkout
def CommitPlan(TempPath: Path, Revision: str, EnvState: dict[str, str]) -> str:
    TreeName = ProcessTools.run(
        ["git", "write-tree"],
        cwd=TempPath,
        env=EnvState,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    return ProcessTools.run(
        ["git", "commit-tree", TreeName, "-p", Revision],
        input="coverage process\n",
        cwd=TempPath,
        env=EnvState,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
