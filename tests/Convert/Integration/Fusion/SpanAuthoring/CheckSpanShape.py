from math import isclose as IsClose, pi as KCirclePi

from interchange.document.Models.DocumentModel import CadDocument
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanParams import (
    KAgainstMm,
    KAlongMm,
)
from tests.Convert.Integration.Fusion.SpanAuthoring.MakeSpanSketch import KSpanCircle


# an independent cylinder formula confirms the body summary survived the typed graph promotion
def CheckSpanShape(Document: CadDocument) -> None:
    Counts = Document.bodies[0].topology
    assert Document.brep is not None and not Document.brep_payloads
    assert (
        Counts.solid_count,
        Counts.face_count,
        Counts.edge_count,
        Counts.vertex_count,
    ) == (1, 3, 2, 2)
    assert Counts.valid and Counts.bounding_box is not None
    assert Counts.volume is not None and Counts.surface_area is not None
    Radius = KSpanCircle.radius
    Height = KAlongMm + KAgainstMm
    assert IsClose(Counts.volume, KCirclePi * Radius * Radius * Height, rel_tol=1e-10)
    assert IsClose(
        Counts.surface_area, 2 * KCirclePi * Radius * (Radius + Height), rel_tol=1e-10
    )
    assert (Counts.bounding_box.minimum.z, Counts.bounding_box.maximum.z) == (
        -KAgainstMm,
        KAlongMm,
    )
