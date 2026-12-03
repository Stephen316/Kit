from dataclasses import dataclass as MakeDataClass
from typing import Literal

from convert.Formats.Fusion.DocumentCodec.Materials.Model.MaterialSpec import (
    MaterialSpec,
)


# a symmetric feature has one distance and one taper shared by both sides
@MakeDataClass(frozen=True, slots=True)
class SymSpanRequest:
    Title: str
    CenterMm: tuple[float, float]
    RadiusMm: float
    AlongExpression: str
    TaperExpression: str
    Material: MaterialSpec
    SketchName: str
    FeatureName: str
    BodyName: str
    SideMode: Literal["symmetric_full", "symmetric_half"]
