from typing import cast as CastValue

from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureDistExt import DistanceExtrude
from tests.Convert.Integration.Fusion.Offsets.CheckOffsetGeom import CheckOffsetGeom
from tests.Convert.Integration.Fusion.Offsets.OffsetCase import OffsetCase
from tests.Convert.Integration.Fusion.SemanticClosure.CheckFrameBindings import (
    CheckDrivers,
)
from tests.Convert.Integration.Fusion.SemanticClosure.CheckFrameProfile import (
    CheckProfile,
)


# the archive must preserve the measured sketch frame and dependency chain alongside world geometry
def CheckFrameGraph(Document: CadDocument, Sample: OffsetCase, PlaneName: str) -> None:
    Reading = Sample.Reading
    assert Reading["settings_pass"] and Reading["geometry_pass"]
    assert Reading["body_solid"] is True
    (Support,) = Document.support_planes
    (Sketch,) = Document.sketches
    Reference, Feature = Document.feature_timeline
    (BodyValue,) = Document.bodies
    (Material,) = Document.materials
    assert Document.source.sha256 == Sample.Digest
    assert Support.name == PlaneName
    assert Sketch.support_plane_id == Support.id
    assert Reference.sketch_id == Feature.sketch_id == Sketch.id
    assert Feature.input_feature_ids == (Reference.id,)
    assert (
        BodyValue.final_feature_id == Feature.id
        and BodyValue.material_id == Material.id
    )
    Timeline = CastValue(list[dict[str, str]], Reading["timeline"])
    assert [Reference.name, Feature.name] == [RowValue["name"] for RowValue in Timeline]
    Definition = Feature.definition
    assert isinstance(Definition, DistanceExtrude)
    assert Definition.SideMode == "two_sided"
    assert Definition.Direction == Support.transform.z_axis
    CheckDrivers(Document, Sample)
    CheckOffsetGeom(Document, Sample)
    CheckProfile(Document, CastValue(dict[str, object], Reading["profile"]))
    assert Document.metadata["fusion.read_only"] is True
    Document.AssertValid()
