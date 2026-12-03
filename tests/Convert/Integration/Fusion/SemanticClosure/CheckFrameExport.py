from json import loads as LoadJson
from pathlib import Path as FilePath

from convert import open_document as OpenDocument
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Commands.CliProcess import CliProcess


# persisted inspection graphs must remain readable but cannot replace an existing native destination
def CheckExport(Document: CadDocument, TmpPath: FilePath) -> None:
    Persisted = TmpPath / "Interchange.json"
    JsonBytes = Document.to_json().encode()
    _ = Persisted.write_bytes(JsonBytes)
    assert OpenDocument(Persisted, strict=True) == Document
    Target = TmpPath / "Existing.f3d"
    Sentinel = b"existing destination"
    _ = Target.write_bytes(Sentinel)
    Refusal = CliProcess(
        TmpPath, "convert", str(Persisted), str(Target), "--overwrite", "--json"
    )
    assert Refusal.returncode == 1 and not Refusal.stdout
    assert "conversion-ready" in LoadJson(Refusal.stderr)["message"]
    assert Target.read_bytes() == Sentinel and Persisted.read_bytes() == JsonBytes
