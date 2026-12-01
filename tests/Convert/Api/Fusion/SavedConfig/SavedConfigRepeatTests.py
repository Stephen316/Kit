from json import loads as LoadJson
from pathlib import Path as FilePath

from convert import open_document as OpenDocument
from interchange import CadDocument
from tests.Convert.Api.Fusion.SavedConfig.ReadConfigRoles import ReadConfigRoles
from tests.Convert.Api.Fusion.SavedParameters.RunParamStage import RunParamStage
from tests.Convert.Api.Fusion.SavedCuboid.SavedCases import KSavedCases
from tests.Convert.Api.Fusion.SavedCuboid.SavedSource import SavedSource


# generated sources must expose deterministic identity reuse through actual preparation and generation processes
def TestCfgRepeat(TmpPath: FilePath) -> None:
    Replay = TmpPath / "Replay"
    Replay.mkdir()
    Request = Replay / "First.json"
    Prepare = RunParamStage(
        "PrepareRequest.py",
        SavedSource(KSavedCases[0]),
        Request,
        ResearchFolder="SavedConfigEnvelope",
    )
    assert Prepare.returncode == 0, Prepare.stderr
    Candidate = Replay / "First.f3d"
    Generate = RunParamStage(
        "GenerateSavedCuboid.py",
        Request,
        Candidate,
        ResearchFolder="SavedConfigEnvelope",
    )
    assert Generate.returncode == 0, Generate.stderr
    Second = Replay / "Second.json"
    Prepared = RunParamStage(
        "PrepareRequest.py", Candidate, Second, ResearchFolder="SavedConfigEnvelope"
    )
    assert Prepared.returncode == 0, Prepared.stderr
    assert LoadJson(Request.read_text()) == LoadJson(Second.read_text())
    Original = Candidate.read_bytes()
    _ = Candidate.replace(TmpPath / "Retained.f3d")
    assert not Candidate.exists()
    Repeated = RunParamStage(
        "GenerateSavedCuboid.py",
        Second,
        Candidate,
        ResearchFolder="SavedConfigEnvelope",
    )
    assert Repeated.returncode == 0, Repeated.stderr
    Payload = Candidate.read_bytes()
    assert Payload == Original
    assert ReadConfigRoles(Payload) == ReadConfigRoles(Original)
    Document = OpenDocument(Payload, source_format="f3d")
    assert Document.metadata["fusion.read_only"] is True
    assert Document == OpenDocument(Original, source_format="f3d")
    Target = Replay / "Persisted.json"
    _ = Target.write_text(Document.to_json(), encoding="utf-8")
    assert CadDocument.from_json(Target.read_text(encoding="utf-8")) == Document
