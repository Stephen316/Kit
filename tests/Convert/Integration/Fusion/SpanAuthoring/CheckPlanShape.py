from math import isclose as IsClose, pi as KCirclePi

from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanSketch import KSpanCircle


# independent cylinder equations check the full placed bounds and the changed shape
def CheckPlanShape(Document: CadDocument, LowMm: str, HighMm: str) -> None:
    Counts = Document.bodies[0].topology
    Bounds = Counts.bounding_box
    Geometry = Document.brep
    assert Bounds is not None and Geometry is not None and Counts.valid
    assert Counts.volume is not None and Counts.surface_area is not None
    Bottom = float.fromhex(LowMm)
    Upper = float.fromhex(HighMm)
    Radius = KSpanCircle.radius
    Height = Upper - Bottom
    assert (Bounds.minimum.x, Bounds.minimum.y, Bounds.minimum.z) == (
        -10.9375,
        1.625,
        Bottom,
    )
    assert (Bounds.maximum.x, Bounds.maximum.y, Bounds.maximum.z) == (
        -5.8125,
        6.75,
        Upper,
    )
    assert (Counts.solid_count, Counts.shell_count) == (1, 1)
    assert (len(Geometry.faces), len(Geometry.edges), len(Geometry.vertices)) == (
        3,
        2,
        2,
    )
    assert sorted(Vertex.point.z for Vertex in Geometry.vertices) == [Bottom, Upper]
    assert IsClose(Counts.volume, KCirclePi * Radius * Radius * Height, rel_tol=1e-14)
    assert IsClose(
        Counts.surface_area, 2 * KCirclePi * Radius * (Radius + Height), rel_tol=1e-14
    )
