from dataclasses import replace as ReplaceData

from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanCircle import (
    ReadSpanCircle,
)
from convert.Geometry.Extrude.Circular.CircularExtrude import BuildCircular
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.Transform import KTransformIdentity


# native metric expectations use the same complete analytic shape as neutral admission
def CompleteSpan(Model: CadDocument, AlongMm: float, AgainstMm: float) -> CadDocument:
    Profile = ReadSpanCircle(Model.sketches[0], Model.support_planes[0].id)
    BodyValue = Model.bodies[0]
    Geometry, Volume, AreaValue, Bounds = BuildCircular(
        BodyValue.id,
        KTransformIdentity,
        Profile,
        -AgainstMm,
        AlongMm,
        Profile.radius,
        Profile.radius,
    )
    Topology = ReplaceData(
        BodyValue.topology, volume=Volume, surface_area=AreaValue, bounding_box=Bounds
    )
    Result = ReplaceData(
        Model, bodies=(ReplaceData(BodyValue, topology=Topology),), brep=Geometry
    )
    Result.AssertValid()
    return Result
