from dataclasses import dataclass as MakeDataClass

from convert.Formats.Fusion.DocumentCodec.Materials.Model.MaterialSpec import (
    MaterialSpec,
)


# explicit authoring inputs retain literal feature intent and the requested body material
@MakeDataClass(frozen=True, slots=True)
class SpanRequest:
    Title: str
    CenterMm: tuple[float, float]
    RadiusMm: float
    AlongExpression: str
    AgainstExpression: str
    TaperExpression: str
    SecondTaperExpression: str
    Material: MaterialSpec
    SketchName: str
    FeatureName: str
    BodyName: str
