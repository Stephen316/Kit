from json import loads as ParseJson
from pathlib import Path as FilePath

from pytest import mark as TestMark

from tests.Research.Controller.RunNativeBoot import RunNativeBoot


# startup defaults must reach a revision pinned child without modifying operator configuration or starting native applications
@TestMark.parametrize("SelectMode", ("desktop", "explicit", "offline", "missing"))
def CheckNativeBoot(TmpPath: FilePath, SelectMode: str) -> None:
    Reply, Arguments, HostBytes = RunNativeBoot(TmpPath, SelectMode)
    RunPath = TmpPath / "Run"
    HostPath = TmpPath / ".kit/desktop/SolidWorksHost.json"
    if SelectMode == "missing":
        assert Reply.returncode != 0 and "native programme requires" in Reply.stderr
        assert not (RunPath / "CatalogueChunk000001.log").exists()
        return
    assert Reply.returncode == 0, Reply.stderr
    assert ParseJson(Reply.stdout)["status"] == "blocked"
    PlanValue = ParseJson((RunPath / "ProgrammeCataloguePlan.json").read_bytes())
    Forwarded = PlanValue["arguments"]
    assert "--workers=3" in Forwarded and "--workers" not in Forwarded
    assert HostPath.read_bytes() == HostBytes
    PrivateHost = RunPath / "ProgrammeSolidWorksHost.json"
    if SelectMode == "offline":
        assert Forwarded == Arguments and not PrivateHost.exists()
        return
    assert "--author-samples" in Forwarded and "--native-ready" in Forwarded
    assert Forwarded[Forwarded.index("--authoring-grid") + 1] == "three-values"
    if SelectMode == "explicit":
        assert Forwarded[Forwarded.index("--solidworks-host") + 1] == str(HostPath)
        assert (
            "--capture-mode=holdout" in Forwarded and "--capture-mode" not in Forwarded
        )
        assert not PrivateHost.exists()
    else:
        assert (
            ParseJson(PrivateHost.read_bytes())["verification_mode"] == "fresh_process"
        )
        assert Forwarded[Forwarded.index("--solidworks-host") + 1] == str(PrivateHost)
