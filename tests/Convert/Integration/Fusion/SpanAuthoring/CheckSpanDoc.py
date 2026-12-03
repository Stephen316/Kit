from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanRoles import CheckSpanRoles
from tests.Convert.Integration.Fusion.SpanAuthoring.CheckSpanShape import CheckSpanShape
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanSketch import KSpanCircle


# comparing the complete modeled relationships catches misplaced labels and appearance during preparation
def CheckSpanDoc(Original: CadDocument, Reopened: CadDocument) -> None:
    Reopened.AssertValid()
    assert Reopened.metadata == {"fusion.read_only": True}
    assert Reopened.configurations == Original.configurations
    (Support,) = Reopened.support_planes
    (Sketch,) = Reopened.sketches
    SketchStep, Extrusion = Reopened.feature_timeline
    (Solid,) = Reopened.bodies
    (Appearance,) = Reopened.materials
    (Requested,) = Original.materials
    assert (
        Support.name == "XY"
        and Support.transform == Original.support_planes[0].transform
    )
    assert (
        Sketch.support_plane_id == Support.id
        and Sketch.name == Original.sketches[0].name
    )
    assert SketchStep.sketch_id == Extrusion.sketch_id == Sketch.id
    assert Extrusion.input_feature_ids == (SketchStep.id,)
    assert [Value.name for Value in Reopened.feature_timeline] == [
        Value.name for Value in Original.feature_timeline
    ]
    assert (
        Solid.name == Original.bodies[0].name and Solid.final_feature_id == Extrusion.id
    )
    assert Solid.material_id == Appearance.id and Appearance.name == Requested.name
    assert (
        Appearance.Density == Requested.Density
        and Appearance.ColorValue == Requested.ColorValue
    )
    (Circle,) = (
        Value for Value in Sketch.entities if isinstance(Value.geometry, CircleGeometry)
    )
    assert Circle.geometry == KSpanCircle and Sketch.closed_profile_entity_ids == (
        (Circle.id,),
    )
    assert Circle.attributes["center_point_id"] in {
        Value.id for Value in Sketch.entities
    }
    CheckSpanRoles(Original, Reopened)
    CheckSpanShape(Reopened)
