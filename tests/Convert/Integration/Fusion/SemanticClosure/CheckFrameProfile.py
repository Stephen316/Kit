from math import isclose as IsClose
from typing import cast as CastValue

from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.Transform import Transform
from interchange.geometry.Models.VectorSpace import SpaceVector


# checking the observed world center distinguishes a correct sketch transform from a plausible rotated solid
def CheckProfile(Document: CadDocument, Profile: dict[str, object]) -> None:
    Matrix = CastValue(list[float], Profile["transform"])
    FrameValue = Transform(
        origin=SpaceVector(Matrix[3] * 10, Matrix[7] * 10, Matrix[11] * 10),
        x_axis=SpaceVector(Matrix[0], Matrix[4], Matrix[8]),
        y_axis=SpaceVector(Matrix[1], Matrix[5], Matrix[9]),
        z_axis=SpaceVector(Matrix[2], Matrix[6], Matrix[10]),
    )
    assert Document.support_planes[0].transform == FrameValue
    (Circle,) = (
        Entity.geometry
        for Entity in Document.sketches[0].entities
        if isinstance(Entity.geometry, CircleGeometry)
    )
    Center = CastValue(list[float], Profile["center_world_cm"])
    for AxisName, Expected in zip(("x", "y", "z"), Center, strict=True):
        Actual = (
            getattr(FrameValue.origin, AxisName)
            + getattr(FrameValue.x_axis, AxisName) * Circle.center.x
            + getattr(FrameValue.y_axis, AxisName) * Circle.center.y
        )
        assert IsClose(Actual, Expected * 10, abs_tol=1e-8)
