from hashlib import sha256 as HashBytes
from json import dumps as DumpJson, loads as LoadJson
from math import isclose as IsClose
from pathlib import Path as FilePath
from pytest import MonkeyPatch as PatchScope

from convert import open_document as OpenDocument
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from tests.Convert.Commands.CliProcess import CliProcess

# the pinned annulus has independently measured curves and linked radius drivers
KAnnularSource = (
    FilePath(__file__).resolve().parents[4]
    / "re/solidworks/v2026/corpus/curves-discovery/D19Annulus.SLDPRT"
)


# neutral chains and edit references must address the same members
def AssertAnnular(Document: CadDocument) -> None:
    (BossStep,) = (
        StepValue
        for StepValue in Document.feature_timeline
        if StepValue.kind == "extrusion"
    )
    assert BossStep.operation == "create"
    assert BossStep.attributes["operation_code"] == 0
    assert BossStep.attributes["solidworks.native_merge_request"] is True
    assert BossStep.attributes["solidworks.configured_output_atom_id"] == 101
    (SketchValue,) = Document.sketches
    Circles = {
        Entity.attributes["object_index"]: Entity
        for Entity in SketchValue.entities
        if isinstance(Entity.geometry, CircleGeometry)
    }
    assert set(Circles) == {1, 2}
    assert SketchValue.closed_profile_entity_ids == ((Circles[2].id,), (Circles[1].id,))
    for Member, DimName, Radius in ((1, "D1", 23.719), (2, "D2", 11.137)):
        Circle = Circles[Member]
        Geometry = Circle.geometry
        assert isinstance(Geometry, CircleGeometry)
        assert not Circle.construction
        assert IsClose(Geometry.radius, Radius)
        (Parameter,) = (
            Candidate
            for Candidate in Document.parameters
            if Candidate.name == DimName and Candidate.id in SketchValue.parameter_ids
        )
        (Relation,) = (
            Candidate
            for Candidate in SketchValue.constraints
            if Candidate.parameter_id == Parameter.id
        )
        Value = Parameter.value.value
        assert isinstance(Value, (int, float))
        assert IsClose(Value, Radius)
        assert Relation.kind == "radius" and Relation.driving
        assert tuple(Reference.entity_id for Reference in Relation.references) == (
            Circle.id,
        )
        assert Relation.provenance is not None
        assert Relation.provenance.spans[0].record_kind == "typed-archive-object"


# both public read modes must expose the same circle owners as the command line process
def TestAnnularRead(TmpPath: FilePath, MonkeyPatch: PatchScope) -> None:
    ArchiveData = KAnnularSource.read_bytes()
    assert HashBytes(ArchiveData).hexdigest() == (
        "2a9846fa9ddc882ef3b848dfc311a7859d102ab9fa7687769cdba88a7b510439"
    )
    for IncludeBrep in (True, False):
        AssertAnnular(
            OpenDocument(
                ArchiveData,
                source_format="solidworks.sldprt",
                strict=True,
                include_brep=IncludeBrep,
            )
        )
    AssertAnnular(ReadAnnularCli(TmpPath, MonkeyPatch))


# the fresh cli must import the same checkout as the sdk assertions
def ReadAnnularCli(TmpPath: FilePath, PatchValue: PatchScope) -> CadDocument:
    with PatchValue.context() as Scope:
        Scope.setenv("PYTHONPATH", str(FilePath(__file__).resolve().parents[4] / "src"))
        CliResult = CliProcess(
            TmpPath, "decode", str(KAnnularSource), "--from", "solidworks.sldprt"
        )
    assert CliResult.returncode == 0, CliResult.stderr
    Report = LoadJson(CliResult.stdout)
    assert Report["partial"] is False
    return CadDocument.from_json(DumpJson(Report["document"]))
