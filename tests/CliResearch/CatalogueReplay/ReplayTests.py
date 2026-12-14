from hashlib import sha256 as HashBytes
from json import loads as ReadJson
from pathlib import Path as FilePath

from pytest import mark as CaseMark

from tests.CliResearch.ResearchClient import ResearchCli
from tests.CliResearch.ResearchRoot import ResearchRoot
from tests.Research.Inference.Authoring.Pipeline.RunPipeline import RunPipeline


# the replay command must bind an unchanged native archive and refuse changed or unqualified inputs
@CaseMark.parametrize(
    "Fault", ("none", "bundle", "receipt", "catalogue", "routine", "missing_mode")
)
def CheckReplay(TmpPath: FilePath, Fault: str) -> None:
    RootPath = ResearchRoot()
    CapturePath = TmpPath / "Capture"
    ReplayPath = TmpPath / "Replay"
    InputPath = CapturePath / "CatalogueResult.json"
    FixtureMode = {"routine": "document_reopen", "missing_mode": "missing_mode"}.get(
        Fault, "fresh_process"
    )
    Setup = ReadJson(
        RunPipeline(
            RootPath / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py",
            CapturePath,
            FixtureMode,
        )
    )
    Original = InputPath.read_bytes()
    Digest = HashBytes(Original).hexdigest()
    if Fault in {"bundle", "receipt"}:
        _ = FilePath(Setup[Fault]).write_bytes(b"changed")
    if Fault == "catalogue":
        _ = InputPath.write_bytes(Original + b"\n")
    Result = ResearchCli(
        TmpPath,
        "catalogue-replay",
        "--catalogue-result",
        str(InputPath),
        "--catalogue-sha256",
        Digest,
        "--sample",
        Setup["sample"],
        "--output",
        str(ReplayPath),
        Checkout=RootPath,
    )
    if Fault != "none":
        assert Result.returncode == 1, Result.stderr
        assert not ReplayPath.exists()
        if Fault == "missing_mode":
            assert "lacks independent fresh-process observations" in Result.stderr
        return
    assert Result.returncode == 2, Result.stderr
    AssertReceipt(ReplayPath, Digest, Setup["member"]["sha256"])
    assert InputPath.read_bytes() == Original
    assert not (TmpPath / "NativeApi").exists()


# published receipts must bind the prior source and the actual emitted document bytes
def AssertReceipt(ReplayPath: FilePath, Digest: str, SourceHash: str) -> None:
    Report = ReadJson((ReplayPath / "Replay.json").read_bytes())
    assert Report["source_catalogue_sha256"] == Digest
    assert Report["archives"] == 1
    assert Report["native_acceptance"] == "not_established"
    assert Report["portable_complete"] is False
    CasePath = ReplayPath / Report["cases"][0]["path"]
    CaseValue = ReadJson(CasePath.read_bytes())["archives"][0]
    assert CaseValue["replay"]["source_sha256"] == SourceHash
    assert CaseValue["replay"]["native_source_evidence"]["independent"] is True
    Evidence = (CasePath.parent / CaseValue["document"]["path"]).read_bytes()
    assert HashBytes(Evidence).hexdigest() == CaseValue["document"]["sha256"]
    Document = ReadJson(Evidence)
    assert Document["kind"] == "catalogue-replay-document"
    assert Document["research_read_status"] == "unqualified"
    assert Document["portable_complete"] is False
    assert Document["native_acceptance"] == "not_established"
    assert "$type" not in Document
    assert (
        CaseValue["replay"]["neutral_sha256"]
        == Document["neutral_sha256"]
        == HashBytes(Document["document_json"].encode("utf-8")).hexdigest()
    )
