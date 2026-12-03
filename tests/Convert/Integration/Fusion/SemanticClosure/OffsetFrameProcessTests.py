from hashlib import sha256 as HashBytes
from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath

from pytest import mark as MarkTests

from convert import open_document as OpenDocument
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Commands.CliProcess import CliProcess
from tests.Convert.Integration.Fusion.SemanticClosure.CheckFrameExport import (
    CheckExport,
)
from tests.Convert.Integration.Fusion.SemanticClosure.CheckFrameGraph import (
    CheckFrameGraph,
)
from tests.Convert.Integration.Fusion.SemanticClosure.ReadFrameSample import (
    ReadFrameSample,
)


# sealed source states must agree across the public sdk and cli while persisted read only output stays gated
@MarkTests.parametrize(
    ("Expanded", "CaseName", "SavedState", "PlaneName"),
    (
        (False, "holdout_a", "edit_offset", "XZ"),
        (True, "holdout_c", "restored", "YZ"),
    ),
)
def TestFrameCli(
    TmpPath: FilePath, Expanded: bool, CaseName: str, SavedState: str, PlaneName: str
) -> None:
    Sample = ReadFrameSample(Expanded, CaseName, SavedState)
    assert HashBytes(Sample.Source.read_bytes()).hexdigest() == Sample.Digest
    SdkDocument = OpenDocument(Sample.Source, strict=True)
    Decoded = TmpPath / "DecodeReport.json"
    Result = CliProcess(TmpPath, "decode", str(Sample.Source), "--output", str(Decoded))
    assert Result.returncode == 0, Result.stderr
    Report = LoadJson(Decoded.read_bytes())
    assert Report["partial"] is False and Report["layer"] == "neutral"
    CliDocument = CadDocument.from_json(DumpJson(Report["document"]))
    assert CliDocument == SdkDocument
    CheckFrameGraph(CliDocument, Sample, PlaneName)
    CheckExport(CliDocument, TmpPath)
    assert HashBytes(Sample.Source.read_bytes()).hexdigest() == Sample.Digest
