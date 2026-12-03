from io import BytesIO as ByteStream
from json import loads as LoadJson
from pathlib import Path as FilePath

from convert import write_document as WriteDocument
from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Api.Fusion.SourceAttributes.RunAttrPath import RunAttrPath


# exact unqualified generation must remain separate from strict publication without native evidence
def CheckAttrStart(
    EntryName: str,
    Document: CadDocument,
    Source: FilePath,
    Target: FilePath,
    Archive: bytes,
) -> None:
    Generated = ByteStream()
    Unqualified = WriteDocument(Document, Generated, destination_format="fusion.f3d")
    assert Generated.getvalue() == Archive
    assert not Unqualified.vendor_loadable and not Unqualified.application_usable
    assert Unqualified.dropped == frozenset()
    Previous = b"unmeasured native destination"
    _ = Target.write_bytes(Previous)
    Published = RunAttrPath(EntryName, Source, Target, "fusion.f3d")
    assert Published.returncode == 1, Published.stdout + Published.stderr
    if EntryName == "sdk":
        assert "ApplicationUsabilityError:" in Published.stderr
    else:
        Report = LoadJson(Published.stderr)
        assert Report["error"] == "ApplicationUsabilityError"
        assert Report["details"]["requirements"] == ["fusion_native_measurement"]
        assert Report["details"]["application_usable"] is False
        assert Report["details"]["vendor_loadable"] is False
    assert Target.read_bytes() == Previous
    assert set(Target.parent.iterdir()) == {Source, Target}
    assert Source.read_text(encoding="utf-8") == Document.to_json()
