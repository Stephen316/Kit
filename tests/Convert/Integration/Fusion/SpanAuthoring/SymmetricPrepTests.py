from dataclasses import replace as ReplaceModel
from hashlib import sha256 as HashBytes
from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath
from typing import cast as CastValue

from pytest import mark as MarkTests, raises as RaisesError

from convert import open_document as OpenDocument
from convert.adapters.Fusion import PrepareNeutral
from interchange import CadDocument
from interchange.Features.FeatureDistExt import DistanceExtrude
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from tests.Convert.Integration.Fusion.SpanAuthoring.AssertHalfWire import AssertHalfWire
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadMetricSeal import (
    ReadSealedFile,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RunSpanCli import RunSpanCli

# the frozen analytic expectations identify independently authored discovery and holdout inputs
KSymGoldenHash = {
    "Half": "e8fc2644a1730917082a0d3624e2c5b73bb74873f9cdfb884de333dce4c927ab",
    "Full": "dbe59e493e1b0c7b52fc310fd750575227b954af3debb8d6f486e092057a887c",
}


# both real preparation routes must preserve distinct authoring inputs and exact symmetric caps
@MarkTests.parametrize(
    "CaseName",
    ("HalfVioletDiscovery", "HalfWhiteHoldout", "FullDiscovery", "FullFractional"),
)
def TestSymPrepare(TmpPath: FilePath, CaseName: str) -> None:
    Source, Stations = ReadSymCase(CaseName)
    Requested = CadDocument.from_json(Source.decode())
    Prepared = PrepareNeutral(Requested)
    SdkFile = TmpPath / "Sdk.f3d"
    _ = SdkFile.write_bytes(Prepared.Payload)
    SdkDoc = OpenDocument(SdkFile, strict=True)
    AssertSymGraph(Requested, SdkDoc)
    AssertHalfWire(Prepared.Payload, Stations)
    AssertSymCli(TmpPath, Source, Requested, Stations)


# a symmetric feature must share exactly one taper role in both sdk and cli admission
def TestHalfSharing(TmpPath: FilePath) -> None:
    Source, _ = ReadSymCase("HalfVioletDiscovery")
    Requested = CadDocument.from_json(Source.decode())
    SketchStep, Extrusion = Requested.feature_timeline
    Definition = Extrusion.definition
    assert isinstance(Definition, DistanceExtrude)
    Changed = ReplaceModel(
        Extrusion, definition=ReplaceModel(Definition, SecondTaperId=None)
    )
    Malformed = ReplaceModel(Requested, feature_timeline=(SketchStep, Changed))
    Malformed.AssertValid()
    with RaisesError(ValueError, match="ordered feature history"):
        _ = PrepareNeutral(Malformed)
    ModelPath = TmpPath / "Malformed.json"
    Target = TmpPath / "Absent.f3d"
    ModelBytes = Malformed.to_json().encode()
    _ = ModelPath.write_bytes(ModelBytes)
    Failure = RunSpanCli(
        TmpPath, "KitCli", "prepare-fusion", str(ModelPath), str(Target)
    )
    assert (
        Failure.returncode == 1
        and not Failure.stdout
        and "Traceback" not in Failure.stderr
    )
    assert (
        set(TmpPath.iterdir()) == {ModelPath} and ModelPath.read_bytes() == ModelBytes
    )


# read exact sealed neutral bytes before calling either preparation entry point
def ReadSymCase(CaseName: str) -> tuple[bytes, tuple[str, ...]]:
    Width = "Half" if CaseName.startswith("Half") else "Full"
    Directory = (
        FilePath(__file__).resolve().parents[5]
        / "re/Fusion/SwarmSpanNativeAudit/SpanPreparation"
        / f"Symmetric{Width}Models"
    )
    Record = LoadJson(ReadSealedFile(Directory / "Golden.json", KSymGoldenHash[Width]))[
        "cases"
    ][CaseName]
    Stations = CastValue(list[str], Record["baseline"]["exact_native_caps_cm"])
    return ReadSealedFile(
        Directory / f"{CaseName}.json", Record["source_sha256"]
    ), tuple(Stations)


# the public projection must retain both role relationships and portable geometry
def AssertSymGraph(Requested: CadDocument, Actual: CadDocument) -> None:
    assert Actual.metadata == {"fusion.read_only": True}
    assert Actual.configurations == Requested.configurations
    (Plane,) = Actual.support_planes
    (Sketch,) = Actual.sketches
    Reference, Feature = Actual.feature_timeline
    (Solid,) = Actual.bodies
    (Material,) = Actual.materials
    (Wanted,) = Requested.materials
    assert (Material.name, Material.Density, Material.ColorValue) == (
        Wanted.name,
        Wanted.Density,
        Wanted.ColorValue,
    )
    assert Solid.material_id == Material.id and Solid.final_feature_id == Feature.id
    assert (
        Solid.name == Requested.bodies[0].name
        and Solid.topology == Requested.bodies[0].topology
    )
    assert (Plane.name, Plane.transform) == (
        Requested.support_planes[0].name,
        Requested.support_planes[0].transform,
    )
    assert (
        Sketch.support_plane_id == Plane.id
        and Sketch.name == Requested.sketches[0].name
    )
    assert Reference.sketch_id == Feature.sketch_id == Sketch.id
    assert Feature.input_feature_ids == (Reference.id,)
    assert (Reference.name, Feature.name) == tuple(
        Entry.name for Entry in Requested.feature_timeline
    )
    AssertSymRoles(Requested, Actual)
    AssertSymSketch(Requested, Actual)


# symmetric half and total modes retain the same two reciprocal owner roles
def AssertSymRoles(Requested: CadDocument, Actual: CadDocument) -> None:
    Feature = Actual.feature_timeline[-1]
    Definition = Feature.definition
    assert isinstance(Definition, DistanceExtrude)
    Along, Taper = Actual.parameters
    Expected = Requested.feature_timeline[-1].definition
    assert isinstance(Expected, DistanceExtrude)
    assert (
        Definition.SideMode == Expected.SideMode
        and Definition.Direction == Expected.Direction
    )
    assert Feature.operation == Requested.feature_timeline[-1].operation
    assert Definition.AgainstParameterId is None and Definition.StartOffsetId is None
    assert Definition.AlongParameterId == Along.id
    assert Definition.TaperParameterId == Definition.SecondTaperId == Taper.id
    assert Feature.parameter_ids == (Along.id, Taper.id)
    for Native, Original in zip(Actual.parameters, Requested.parameters, strict=True):
        assert Native.owner_id == Feature.id and Native.name == Original.name
        assert Native.value == Original.value
        assert Native.expression is not None and Original.expression is not None
        assert Native.expression.source == Original.expression.source


# the sketch circle retains its placement and its independently linked center
def AssertSymSketch(Requested: CadDocument, Actual: CadDocument) -> None:
    Sketch = Actual.sketches[0]
    (Circle,) = (
        Entry for Entry in Sketch.entities if isinstance(Entry.geometry, CircleGeometry)
    )
    (Expected,) = (
        Entry
        for Entry in Requested.sketches[0].entities
        if isinstance(Entry.geometry, CircleGeometry)
    )
    assert Circle.geometry == Expected.geometry
    assert Sketch.closed_profile_entity_ids == ((Circle.id,),)
    assert Circle.attributes["center_point_id"] in {
        Entry.id for Entry in Sketch.entities
    }


# actual preparation and decoding subprocesses must preserve custody and keep acceptance flags false
def AssertSymCli(
    Directory: FilePath,
    Source: bytes,
    Requested: CadDocument,
    Stations: tuple[str, ...],
) -> None:
    ModelPath = Directory / "Source.json"
    Target = Directory / "Candidate.f3d"
    _ = ModelPath.write_bytes(Source)
    Result = RunSpanCli(
        Directory, "KitCli", "prepare-fusion", str(ModelPath), str(Target)
    )
    assert Result.returncode == 0, Result.stderr
    Payload = Target.read_bytes()
    assert LoadJson(Result.stdout) == {
        "candidate_bytes": len(Payload),
        "candidate_sha256": HashBytes(Payload).hexdigest(),
        "status": "prepared",
        "vendor_loadable": False,
        "application_usable": False,
    }
    Strict = OpenDocument(Target, strict=True)
    AssertSymGraph(Requested, Strict)
    AssertHalfWire(Payload, Stations)
    ReportPath = Directory / "DecodeReport.json"
    Decode = RunSpanCli(
        Directory, "KitCli", "decode", str(Target), "--output", str(ReportPath)
    )
    assert Decode.returncode == 0, Decode.stderr
    Report = LoadJson(ReportPath.read_bytes())
    assert Report["partial"] is False
    assert CadDocument.from_json(DumpJson(Report["document"])) == Strict
    assert ModelPath.read_bytes() == Source and Target.read_bytes() == Payload
