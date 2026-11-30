import json as JsonTools
import subprocess as ProcessTools
import sys as SysTools
from pathlib import Path

from tests.Policy.GeneratedCoverage.CreatePlan import CreatePlan


# deleted real planning inputs must retain raw source access without crashing the production reconstruction path
def CheckRemoval(TmpPath: Path) -> None:
    Revision, HeadSha, EnvState = CreatePlan(TmpPath, "removedinput")
    RootPath = Path(__file__).resolve().parents[3]
    Result = ProcessTools.run(
        [
            SysTools.executable,
            "-c",
            (
                "import json,sys;from Bundle.PlanBundle import PlanBundle;"
                + "from Bundle.ReadChanges import ReadChanges;from Planning.ReadBlob import ReadBlob;"
                + "e=json.loads(sys.argv[1]);files=ReadChanges(e);"
                + "proof=PlanBundle(e,{'PolicyRevision':e['base_sha']},files);"
                + "print(json.dumps({'proof':proof,'files':files,'before':"
                + "len(ReadBlob(e['base_sha'],'Documentation/Planning/SdkScopes.json'))}))"
            ),
            JsonTools.dumps(
                {"head_sha": HeadSha, "base_sha": Revision, "merge_base_sha": Revision}
            ),
        ],
        cwd=TmpPath,
        env={**EnvState, "PYTHONPATH": str(RootPath / ".github/scripts/Review")},
        capture_output=True,
        text=True,
        check=False,
        timeout=180,
    )
    assert Result.returncode == 0, Result.stderr
    ResultData = JsonTools.loads(Result.stdout)
    assert ResultData["proof"] is None
    assert ResultData["before"] > 0
    assert {
        "filename": "Documentation/Planning/SdkScopes.json",
        "status": "removed",
    } in ResultData["files"]
    assert any(
        Entry["filename"].startswith("Documentation/Planning/Generated/")
        for Entry in ResultData["files"]
    )
