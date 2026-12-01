from dataclasses import replace as ReplaceData
from io import BytesIO as ByteStream
from json import loads as LoadJson
from pathlib import Path as FilePath
from xml.etree import ElementTree as XmlTree
from zipfile import ZipFile as ZipArchive

from pytest import mark as TestMark, raises as RaisesError

from convert import convert as ConvertInput
from convert import open_document as OpenDocument
from convert import write_document as WriteDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.VectorPlane import PlaneVector
from interchange.Records.RecordParameter import Parameter, ParameterValue
from tests.Convert.Commands.CliProcess import CliProcess
from tests.Convert.Qualification.TypedPart import TypedPart


# a standalone sketch exposes the native write boundary without relying on generating feature guards
def MakeProfile(Operand: str) -> CadDocument:
    Document = TypedPart()
    Sketch = Document.sketches[0]
    Entity = Sketch.entities[0]
    OtherSketch = ReplaceData(
        Sketch,
        id="foreign-sketch",
        name="Foreign sketch",
        entities=(
            ReplaceData(
                Entity,
                id="foreign-circle",
                geometry=CircleGeometry(PlaneVector(25.0, 0.0), 4.0),
            ),
        ),
        closed_profile_entity_ids=(),
    )
    ParameterValueData = Parameter(
        "profile-size", "Profile size", ParameterValue(20.0), owner_id=Sketch.id
    )
    return ReplaceData(
        Document,
        sketches=(
            ReplaceData(Sketch, closed_profile_entity_ids=((Operand,),)),
            OtherSketch,
        ),
        parameters=(ParameterValueData,),
        feature_timeline=(),
        bodies=(),
        capabilities=frozenset(),
    )


# native object and geometry records must account for both independent sketches
def ReadNativeXml(Target: FilePath) -> None:
    with ZipArchive(Target) as Archive:
        RootValue = XmlTree.fromstring(Archive.read("Document.xml"))
    Names = {
        Record.get("name")
        for Record in RootValue.findall("./Objects/Object")
        if Record.get("type") == "Sketcher::SketchObject"
    }
    Circles: set[tuple[float, float]] = set()
    for Record in RootValue.findall("./ObjectData/Object"):
        if Record.get("name") in Names:
            (Circle,) = Record.findall(
                "./Properties/Property[@name='Geometry']/GeometryList/Geometry/Circle"
            )
            Circles.add(
                (float(Circle.attrib["CenterX"]), float(Circle.attrib["Radius"]))
            )
    assert len(Names) == 2 and Circles == {(0.0, 10.0), (25.0, 4.0)}


# valid local profiles must still serialize as native sketches through both public sdk routes
def CheckOwnProfile(TmpPath: FilePath) -> None:
    Document = MakeProfile("circle")
    Source = TmpPath / "source.json"
    _ = WriteDocument(Document, Source)
    WritePath = TmpPath / "sdk.FCStd"
    ConvertPath = TmpPath / "convert.FCStd"
    Options = {"require_native_transfers": True}
    _ = WriteDocument(Document, WritePath, allow_carrier=False, values=Options)
    _ = ConvertInput(Source, ConvertPath, allow_carrier=False, write_values=Options)
    for Target in (WritePath, ConvertPath):
        ReadNativeXml(Target)
        Reopened = OpenDocument(Target)
        assert Reopened.sketches[0].closed_profile_entity_ids == (("circle",),)


# inspection must retain invalid links while public native writes refuse before publication
@TestMark.parametrize("Operand", ("foreign-circle", "profile-size"))
def CheckBadProfile(TmpPath: FilePath, Operand: str) -> None:
    Document = MakeProfile(Operand)
    Source = TmpPath / "source.json"
    _ = WriteDocument(Document, Source)
    assert OpenDocument(Source) == Document
    Original = Source.read_bytes()
    Existing = TmpPath / "native.FCStd"
    _ = Existing.write_bytes(b"existing destination")
    Missing = TmpPath / "missing" / Existing.name
    Stream = ByteStream(b"existing stream")
    Options = {"require_native_transfers": True}

    for Target in (Existing, Missing, Stream):
        with RaisesError(ValueError, match="profile member.*outside sketch"):
            _ = WriteDocument(
                Document,
                Target,
                destination_format="freecad.fcstd",
                overwrite=True,
                validate=False,
                allow_carrier=False,
                values=Options,
            )
    with RaisesError(ValueError, match="profile member.*outside sketch"):
        _ = ConvertInput(
            Source, Existing, overwrite=True, allow_carrier=False, write_values=Options
        )
    assert Existing.read_bytes() == b"existing destination"
    assert not Missing.parent.exists()
    assert Stream.getvalue() == b"existing stream"
    assert Source.read_bytes() == Original


# the command keeps its stronger history requirement for standalone profile inspection input
@TestMark.parametrize("Operand", ("circle", "foreign-circle"))
def CheckCliProfile(TmpPath: FilePath, Operand: str) -> None:
    Document = MakeProfile(Operand)
    Source = TmpPath / "source.json"
    _ = WriteDocument(Document, Source)
    Original = Source.read_bytes()
    Target = TmpPath / "native.FCStd"
    _ = Target.write_bytes(b"existing destination")
    Result = CliProcess(
        TmpPath, "convert", str(Source), str(Target), "--overwrite", "--json"
    )
    assert Result.returncode == 1 and not Result.stdout
    assert "MissingFeatureHistory" in LoadJson(Result.stderr)["message"]
    assert Target.read_bytes() == b"existing destination"
    assert Source.read_bytes() == Original
