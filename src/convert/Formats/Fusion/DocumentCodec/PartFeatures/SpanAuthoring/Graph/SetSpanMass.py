from math import pi as CirclePi

from convert.Formats.Fusion.DocumentCodec.Model.AuthorState import AuthorState
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanPlan import (
    SpanPlan,
)
from convert.Formats.Fusion.DocumentCodec.Values.ReadObjects import (
    ReadObject,
    ReadSeries,
)


# analytic cylinder moments keep authored cache and exact physical stations consistent
def SetSpanMass(Author: AuthorState, PlanValue: SpanPlan) -> None:
    Model = PlanValue.Cylinder
    Radius = Model.Radius / 10
    Across, Depth = Model.BasePoint[0] / 10, Model.BasePoint[1] / 10
    Midpoint = (PlanValue.LowerCm + PlanValue.UpperCm) / 2
    Height = PlanValue.UpperCm - PlanValue.LowerCm
    Volume = CirclePi * Radius**2 * Height
    Lateral = (3 * Radius**2 + Height**2) / 12
    (Entry,) = ReadSeries(Author.FindEntity("body").FieldValues["cache"])
    Fields = ReadObject(ReadObject(Entry)["fields"])
    Fields.update(
        volume=Volume,
        area=2 * CirclePi * Radius * (Radius + Height),
        cog={"x": Across, "y": Depth, "z": Midpoint},
        moi={
            "x": Volume * (Lateral + Depth**2 + Midpoint**2),
            "y": Volume * (Lateral + Across**2 + Midpoint**2),
            "z": Volume * (Radius**2 / 2 + Across**2 + Depth**2),
        },
        moiOffDiag={
            "x": -Volume * Across * Depth,
            "y": -Volume * Across * Midpoint,
            "z": -Volume * Depth * Midpoint,
        },
    )
