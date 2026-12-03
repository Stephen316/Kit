from dataclasses import replace as ReplaceValue
from pathlib import Path as FilePath
from subprocess import run as RunProcess
from sys import executable as KPythonPath

from pytest import mark as TestMark, raises as RaisesError

from convert import open_document as OpenDocument, write_document as WriteDocument
from convert.adapters.Fusion.Bridge.EncodeDocument import EncodeDocument
from interchange.Records.RecordSource import CadSource
from tests.Convert.Api.Fusion.AdapterCases import AdapterCase


# crossing the actual native archive boundary must preserve standard source custody and refuse unencoded extensions
@TestMark.parametrize("CaseName", ("attributes", "container", "application", "format"))
def TestSourceWire(TmpPath: FilePath, CaseName: str) -> None:
    Source = TmpPath / "Source.f3d"
    Payload = EncodeDocument(AdapterCase("parameter"))
    _ = Source.write_bytes(Payload)
    Document = OpenDocument(Source, source_format="fusion.f3d")
    assert Document.source.path == str(Source.resolve())
    assert EncodeDocument(Document) == Payload
    Provenance = CadSource(
        "interchange.json" if CaseName == "format" else "fusion.f3d",
        Document.source.path,
        Document.source.sha256,
        container_version="7" if CaseName == "container" else "",
        application_version="2706.1.17" if CaseName == "application" else "",
        attributes=(
            {"manufacturing.release": {"revision": "C"}}
            if CaseName == "attributes"
            else {}
        ),
    )
    Altered = ReplaceValue(Document, source=Provenance)
    Target = TmpPath / "Target.f3d"
    Previous = b"existing output"
    _ = Target.write_bytes(Previous)
    with RaisesError(ValueError, match="cannot preserve source attributes"):
        _ = EncodeDocument(Altered)
    with RaisesError(ValueError, match="cannot preserve source attributes"):
        _ = WriteDocument(
            Altered,
            Target,
            destination_format="f3d",
            overwrite=True,
            allow_carrier=False,
        )
    assert Target.read_bytes() == Previous
    assert Source.read_bytes() == Payload and set(TmpPath.iterdir()) == {Source, Target}


# the fresh sdk launcher must reject path arguments before reading or replacing fixture files
@TestMark.parametrize("Extra", (False, True))
def TestSdkBoundary(TmpPath: FilePath, Extra: bool) -> None:
    Directory = TmpPath / "case"
    Directory.mkdir()
    Source = Directory / "design.json"
    Original = AdapterCase("parameter").to_json()
    _ = Source.write_text(Original, encoding="utf-8")
    Outside = TmpPath / "outside.json"
    _ = Outside.write_bytes(b"outside sentinel")
    Refused = RunProcess(
        (
            KPythonPath,
            str(FilePath(__file__).with_name("RunAttrSdk.py")),
            *(("interchange.json", str(Outside)) if Extra else (str(Outside),)),
        ),
        cwd=Directory,
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )
    assert Refused.returncode == 1, Refused.stdout + Refused.stderr
    assert "source-attribute fixture" in Refused.stderr.lower()
    assert Source.read_text(encoding="utf-8") == Original
    assert Outside.read_bytes() == b"outside sentinel"
    assert set(Directory.iterdir()) == {Source}
