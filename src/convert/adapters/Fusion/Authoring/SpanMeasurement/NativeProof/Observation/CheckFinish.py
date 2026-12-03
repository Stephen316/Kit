from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofList,
    ProofMap,
    ProofObject,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# native property metadata is checked before a typed material scalar is compared
def PropertyValue(
    Properties: dict[str, object], NameValue: str, KindValue: str, Editable: bool
) -> object:
    Fields = {"name", "object_type", "value"}
    if Editable:
        Fields.add("read_only")
    Value = ProofMap(
        Properties.get(NameValue),
        Fields,
        NameValue,
    )
    RequireProof(
        Value["object_type"] == f"adsk::core::{KindValue}Property"
        and (not Editable or Value["read_only"] is False),
        NameValue,
    )
    return Value["value"]


# only a display byte whose exact normalized value equals the neutral channel can attest it
def ChannelByte(Value: float) -> int:
    Channel = round(Value * 255)
    RequireProof(
        0 <= Channel <= 255 and (Channel / 255).hex() == Value.hex(),
        "exact native appearance channel",
    )
    return Channel


# observe both effective native display and the underlying opaque color without coercing payload types
def CheckFinish(
    Appearance: dict[str, object],
    BodyValue: dict[str, object],
    Request: SpanRequest,
) -> None:
    Color = Request.Material.Color
    Channels = [
        ChannelByte(Value)
        for Value in (
            Color.RedValue,
            Color.GreenValue,
            Color.BlueValue,
            Color.AlphaValue,
        )
    ]
    Properties = ProofObject(Appearance["properties"], "native appearance properties")
    for Value in (
        Appearance["effective_rgba"],
        BodyValue["appearance_rgba"],
        PropertyValue(Properties, "opaque_albedo", "Color", False),
    ):
        ChannelsRead = ProofList(Value, 4, "native RGBA")
        RequireProof(
            all(type(ItemValue) is int for ItemValue in ChannelsRead)
            and ChannelsRead == Channels,
            "exact native RGBA",
        )
    Traits = ProofMap(
        Appearance["traits"],
        {
            "roughness",
            "hasTexture",
            "isUsed",
            "isValid",
            "colorTexture_connected",
            "normalTexture_connected",
            "roughnessTexture_connected",
        },
        "native appearance traits",
    )
    for NameValue in (
        "hasTexture",
        "colorTexture_connected",
        "normalTexture_connected",
        "roughnessTexture_connected",
    ):
        RequireProof(Traits[NameValue] is False, "native texture-free appearance")
    RequireProof(
        Traits["isUsed"] is True and Traits["isValid"] is True,
        "valid native appearance use",
    )
    Roughness = ProofFloat(
        PropertyValue(Properties, "surface_roughness", "Float", False),
        "native roughness",
    )
    RequireProof(
        ProofFloat(Traits["roughness"], "native roughness trait").hex()
        == Roughness.hex(),
        "native roughness reciprocity",
    )
