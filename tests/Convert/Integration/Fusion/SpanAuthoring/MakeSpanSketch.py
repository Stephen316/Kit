from interchange.Enums.EnumGeometry import GeometryKind
from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry
from interchange.geometry.Models.Sketch import Sketch, SketchEntity
from interchange.geometry.Models.VectorPlane import PlaneVector

# an asymmetric center catches axis swaps without using captured profile coordinates
KSpanCircle = CircleGeometry(PlaneVector(-8.375, 4.1875), 2.5625)


# point and curve identities make the one closed profile independently editable
def MakeSpanSketch(PlaneId: str) -> Sketch:
    return Sketch(
        "profile",
        "Offset circle profile",
        PlaneId,
        (
            SketchEntity(
                "origin",
                GeometryKind.KPoint,
                PointGeometry(PlaneVector(0, 0)),
                fixed=True,
            ),
            SketchEntity(
                "center", GeometryKind.KPoint, PointGeometry(KSpanCircle.center)
            ),
            SketchEntity(
                "circle",
                GeometryKind.KCircle,
                KSpanCircle,
                attributes={"center_point_id": "center"},
            ),
        ),
        closed_profile_entity_ids=(("circle",),),
    )
