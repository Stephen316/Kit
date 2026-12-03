from json import dumps as DumpJson, loads as LoadJson
from pathlib import Path as FilePath

from pytest import raises as RaisesError

from convert import open_document as OpenDocument
from convert.adapters.Fusion import SpanCandidate
from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckDirectSave import (
    CheckDirectSave,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckPriorBox import (
    CheckPriorBox,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.BuildSpanPlan import (
    BuildSpanPlan,
)
from interchange import CadDocument
from tests.Convert.Integration.Fusion.SpanMeasurement.ReadMetricSeal import (
    ReadSealedFile,
)
from tests.Convert.Integration.Fusion.SpanMeasurement.RunSpanCli import RunSpanCli

# the frozen candidate pins the direct finish roles before the real driver edit
KGreenCandidate = "23f2faa5f5d4516f79101df9c45c6d0978d05f08d99d76f30a992c9a4200daba"

# the actual native edit is separately digest bound to the reopened archive
KGreenEdited = "78c3c2b6876da9800d542efc304f3aded4e812eb2c61c2ce6c9b0c1402a726af"

# the independent neutral request anchors both predicted graph states
KGreenSource = "b459547cffd0f22a977bd857cb2e5c104f3fce41da654f63133dd254c4a8ae8e"


# a real edited archive retains the new driver geometry and the preceding derived texture box
def TestGreenDriver(TmpPath: FilePath) -> None:
    Fixture = (
        FilePath(__file__).resolve().parents[5]
        / "re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctTargetModels/GreenDriverSave"
    )
    Source = ReadSealedFile(Fixture / "Source.json", KGreenSource)
    Candidate = ReadSealedFile(Fixture / "Candidate.f3d", KGreenCandidate)
    Edited = ReadSealedFile(Fixture / "Edited.f3d", KGreenEdited)
    Model = CadDocument.from_json(Source.decode())
    PlanValue = BuildSpanPlan(
        Model, SpanCandidate(Candidate), "11.183 mm", "24.1725 mm"
    )
    Current = PlanValue.Along.Expected
    Saved = TmpPath / "Edited.f3d"
    _ = Saved.write_bytes(Edited)
    Document = OpenDocument(Saved, strict=True)
    AssertGreenDoc(Document, Current)
    AssertGreenBox(Candidate, Edited, PlanValue.Baseline, Current)
    AssertGreenCli(TmpPath, Saved, Document)
    assert Saved.read_bytes() == Edited


# strict readback verifies the edited dimension and its modeled geometry and material
def AssertGreenDoc(Document: CadDocument, Expected: CadDocument) -> None:
    assert Document.source.sha256 == KGreenEdited
    assert Document.metadata == {"fusion.read_only": True}
    (Solid,) = Document.bodies
    (Material,) = Document.materials
    (Requested,) = Expected.materials
    assert Solid.material_id == Material.id
    assert (Material.name, Material.Density, Material.ColorValue) == (
        Requested.name,
        Requested.Density,
        Requested.ColorValue,
    )
    assert Solid.topology == Expected.bodies[0].topology
    for Actual, Control in zip(Document.parameters, Expected.parameters, strict=True):
        assert Actual.name == Control.name and Actual.value == Control.value
        assert Actual.owner_id == Document.feature_timeline[-1].id
        assert Actual.expression is not None and Control.expression is not None
        assert Actual.expression.source == Control.expression.source


# treating the edited geometry as the preceding box must fail the exact archive proof
def AssertGreenBox(
    Candidate: bytes, Edited: bytes, Previous: CadDocument, Current: CadDocument
) -> None:
    assert CheckDirectSave(
        Candidate, KGreenCandidate, Edited, KGreenEdited, StableDriver=True
    ) == {"body_texture_mapping", "legacy_appearance"}
    assert CheckPriorBox(Edited, KGreenEdited, ReadSpanSpec(Previous)) == (
        "0x1.9800000000000p+1",
        "-0x1.1400000000000p+2",
        "-0x1.04d4fdf3b645ap+0",
    )
    with RaisesError(ValueError, match="cache differs from preceding analytic bounds"):
        _ = CheckPriorBox(Edited, KGreenEdited, ReadSpanSpec(Current))


# the actual command line decode must return the same complete neutral result as the sdk
def AssertGreenCli(Directory: FilePath, Saved: FilePath, Document: CadDocument) -> None:
    ReportPath = Directory / "DecodeReport.json"
    Result = RunSpanCli(
        Directory, "KitCli", "decode", str(Saved), "--output", str(ReportPath)
    )
    assert Result.returncode == 0, Result.stderr
    Report = LoadJson(ReportPath.read_bytes())
    assert Report["layer"] == "neutral" and Report["partial"] is False
    assert CadDocument.from_json(DumpJson(Report["document"])) == Document
