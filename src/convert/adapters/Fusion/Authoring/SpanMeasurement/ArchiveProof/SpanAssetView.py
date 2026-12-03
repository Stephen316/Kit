from dataclasses import dataclass as MakeDataClass

from convert.Formats.Fusion.EntityCodec.Model.ValueTypes import KEntityValue
from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset
from convert.Formats.Fusion.MaterialCodec.Package.Model.MaterialPackage import (
    MaterialPackage,
)


# retaining intrinsic and active assets exposes overrides despite identical effective colors
@MakeDataClass(frozen=True, slots=True)
class SpanAssetView:
    Package: MaterialPackage
    Physical: MaterialAsset
    Structural: MaterialAsset
    Intrinsic: MaterialAsset
    Active: MaterialAsset
    Legacy: MaterialAsset | None
    PhysicalFields: dict[str, KEntityValue]
    VisualFields: dict[str, KEntityValue]
