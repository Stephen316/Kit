from dataclasses import replace as ReplaceValue
from pathlib import Path as FilePath

from pytest import mark as TestMark

from convert import open_document as OpenDocument
from convert.Formats.Fusion.DocumentCodec.EmitDocument import EmitDocument
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from tests.Convert.Api.Fusion.SourceAttributes.CheckAttrStart import CheckAttrStart
from tests.Convert.Api.Fusion.SourceAttributes.RunAttrPath import RunAttrPath


# both public entry points must preserve source owned release data or refuse before output staging
@TestMark.parametrize("EntryName", ("sdk", "convert", "KitCli"))
def CheckAttrCase(EntryName: str, TmpPath: FilePath) -> None:
    Archive = EmitDocument(
        DocumentSpec(
            "Manufacturing record",
            "height",
            17.0,
            ProfileKind="rectangle",
            ConstrainRectangle=True,
        )
    )
    Clean = OpenDocument(Archive, source_format="fusion.f3d")
    Source = TmpPath / "design.json"
    Target = TmpPath / "design.f3d"
    Neutral = TmpPath / "converted.json"
    _ = Source.write_text(Clean.to_json(), encoding="utf-8")
    CheckAttrStart(EntryName, Clean, Source, Target, Archive)
    Release = {
        "manufacturing.release": {
            "part_number": "BRACKET-001",
            "revision": "C",
            "state": "released",
        }
    }
    Bound = ReplaceValue(Clean, source=ReplaceValue(Clean.source, attributes=Release))
    Original = Bound.to_json()
    _ = Source.write_text(Original, encoding="utf-8")
    assert OpenDocument(Source, source_format="interchange.json").source == Bound.source
    Preserved = RunAttrPath(EntryName, Source, Neutral, "interchange.json")
    assert Preserved.returncode == 0, Preserved.stderr
    assert (
        OpenDocument(Neutral, source_format="interchange.json").source == Bound.source
    )
    Prior = b"occupied native destination"
    _ = Target.write_bytes(Prior)
    Refused = RunAttrPath(EntryName, Source, Target, "fusion.f3d")
    assert Refused.returncode == 1, Refused.stdout + Refused.stderr
    assert (
        "Fusion encoding cannot preserve source attributes or version extensions"
        in Refused.stderr
    )
    assert Target.read_bytes() == Prior
    assert Source.read_text(encoding="utf-8") == Original
    assert set(TmpPath.iterdir()) == {Source, Target, Neutral}
