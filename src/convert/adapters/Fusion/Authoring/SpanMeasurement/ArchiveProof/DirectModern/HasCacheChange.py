from math import isfinite as IsFinite
from struct import pack as PackBytes, unpack as UnpackBytes

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)
from convert.Formats.Fusion.EntityCodec.Model.ValueStruct import ValueStruct
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue


# the dormant body cache has four single precision channels and cannot select the active color
def CacheBytes(Material: SpanAssetView) -> bytes:
    Cache = Material.VisualFields["CustomizedColor"]
    if Material.VisualFields["UseCustomizedColor"] is not False or not isinstance(
        Cache, ValueStruct
    ):
        raise ValueError(
            "Fusion direct finish requires an inactive typed body color cache"
        )
    Fields = Cache.Fields
    if tuple(Field.FieldName for Field in Fields) != ("red", "green", "blue", "alpha"):
        raise ValueError(
            "Fusion direct finish color cache has an invalid field inventory"
        )
    Encoded = bytearray()
    for Field in Fields:
        Value = Field.Value
        if (
            not isinstance(Value, float)
            or not IsFinite(Value)
            or not 0.0 <= Value <= 1.0
        ):
            raise ValueError(
                "Fusion direct finish body cache requires normalized channels"
            )
        Channel = PackBytes("<f", Value)
        if UnpackBytes("<f", Channel)[0] != Value:
            raise ValueError("Fusion direct finish color cache is not single precision")
        Encoded.extend(Channel)
    return bytes(Encoded)


# fresh direct authoring seeds the disabled cache from the active opaque scalar color
def CheckCacheSeed(Material: SpanAssetView, Cache: bytes) -> None:
    Field = AssetFields(Material.Active.Properties).get("opaque_albedo")
    Color = Field.Value if Field is not None else None
    if not isinstance(Color, ColorValue):
        raise ValueError("Fusion direct finish has no typed active opaque color")
    Channels = (Color.RedValue, Color.GreenValue, Color.BlueValue, Color.AlphaValue)
    if any(not IsFinite(Value) or not 0.0 <= Value <= 1.0 for Value in Channels):
        raise ValueError(
            "Fusion direct finish active color requires normalized channels"
        )
    if Cache != PackBytes("<ffff", *Channels):
        raise ValueError(
            "Fusion direct finish candidate cache disagrees with its active color"
        )


# body field comparison retains exact signed cache bits even when the cache is disabled
def HasCacheChange(Actual: SpanAssetView, Candidate: SpanAssetView) -> bool:
    for Source, Wanted in (
        (Actual.PhysicalFields, Candidate.PhysicalFields),
        (Actual.VisualFields, Candidate.VisualFields),
    ):
        Omitted = {"assetReference", "ProteinAssetManager", "CustomizedColor"}
        CheckSpanShape(
            {
                NameValue: Value
                for NameValue, Value in Source.items()
                if NameValue not in Omitted
            },
            {
                NameValue: Value
                for NameValue, Value in Wanted.items()
                if NameValue not in Omitted
            },
            "direct finish body binding",
        )
    Initial = CacheBytes(Candidate)
    CheckCacheSeed(Candidate, Initial)
    return CacheBytes(Actual) != Initial
