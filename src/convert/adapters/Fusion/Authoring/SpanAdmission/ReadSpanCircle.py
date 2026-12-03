from sys import float_info as FloatInfo

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from interchange.Enums.EnumGeometry import GeometryKind
from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry
from interchange.geometry.Models.Sketch import Sketch, SketchEntity
from interchange.geometry.Models.VectorPlane import PlaneVector


# the sketch must bind the full circle to its own editable center and origin
def ReadSpanCircle(Profile: Sketch, PlaneId: str) -> CircleGeometry:
    if len(Profile.entities) != 3:
        raise ValueError("Fusion span requires an origin, a free center and one circle")
    Origin, Center, Circle = Profile.entities
    Carrier = Circle.geometry
    if not isinstance(Carrier, CircleGeometry):
        raise ValueError("Fusion span requires one analytic circle")
    CenterX, CenterY, Radius = Carrier.center.x, Carrier.center.y, Carrier.radius
    Dimensions = (CenterX, CenterY, Radius)
    if (
        not all(
            type(Value) in (float, int)
            and -FloatInfo.max <= Value <= FloatInfo.max
            and Value / 10 * 10 == Value
            for Value in Dimensions
        )
        or Radius <= 0
    ):
        raise ValueError("Fusion span circle needs exact finite millimeter dimensions")
    Geometry = CircleGeometry(
        PlaneVector(float(CenterX), float(CenterY)), float(Radius)
    )
    Points = (
        SketchEntity(
            Origin.id,
            GeometryKind.KPoint,
            PointGeometry(PlaneVector(0.0, 0.0)),
            fixed=True,
        ),
        SketchEntity(Center.id, GeometryKind.KPoint, PointGeometry(Geometry.center)),
        SketchEntity(
            Circle.id,
            GeometryKind.KCircle,
            Geometry,
            attributes={"center_point_id": Center.id},
        ),
    )
    CheckSpanShape(
        Profile,
        Sketch(
            Profile.id,
            Profile.name,
            PlaneId,
            Points,
            closed_profile_entity_ids=((Circle.id,),),
        ),
        "circle sketch or selected profile",
    )
    return Geometry
