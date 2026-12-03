from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath

from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Commands.CliProcess import CliProcess


# the independent cli process must return the sdk graph and preserve an occupied native destination
def CheckSpanCli(TmpPath: FilePath, Candidate: FilePath, Reopened: CadDocument) -> None:
    ReportPath = TmpPath / "DecodeReport.json"
    Decode = CliProcess(TmpPath, "decode", str(Candidate), "--output", str(ReportPath))
    assert Decode.returncode == 0, Decode.stderr
    Report = LoadJson(ReportPath.read_bytes())
    assert Report["layer"] == "neutral" and Report["partial"] is False
    Loaded = CadDocument.from_json(DumpJson(Report["document"]))
    assert Loaded == Reopened
    Source = TmpPath / "Interchange.json"
    DataBytes = Loaded.to_json().encode()
    _ = Source.write_bytes(DataBytes)
    Target = TmpPath / "Existing.f3d"
    Sentinel = b"occupied output"
    _ = Target.write_bytes(Sentinel)
    Existing = set(TmpPath.iterdir())
    Refusal = CliProcess(
        TmpPath, "convert", str(Source), str(Target), "--overwrite", "--json"
    )
    assert Refusal.returncode == 1 and not Refusal.stdout
    assert "conversion-ready" in LoadJson(Refusal.stderr)["message"]
    assert Target.read_bytes() == Sentinel and Source.read_bytes() == DataBytes
    assert set(TmpPath.iterdir()) == Existing
