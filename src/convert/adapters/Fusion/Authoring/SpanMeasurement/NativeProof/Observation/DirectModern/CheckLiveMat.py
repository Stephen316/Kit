from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckFinish import (
    CheckFinish,
    PropertyValue,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckLinks import (
    CheckLinks,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofList,
    ProofMap,
    ProofObject,
    ProofText,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# a strict saved peer is required before an empty control label can use a bound ui name
def CheckLiveMat(
    BodyValue: dict[str, object],
    Scene: dict[str, object],
    Request: SpanRequest,
    SavedLabel: tuple[str, str] | None = None,
    TargetColor: tuple[int, int, int, int] | None = None,
) -> None:
    Material = ProofMap(
        Scene["physical_material"],
        {"id", "name", "valid", "properties", "intrinsic_appearance"},
        "direct native physical material",
    )
    Appearance = ProofMap(
        Scene["appearance"],
        {"id", "name", "effective_rgba", "properties", "traits"},
        "direct active appearance",
    )
    Intrinsic = ProofMap(
        Material["intrinsic_appearance"],
        {
            "id",
            "name",
            "valid",
            "roughness",
            "hasTexture",
            "isUsed",
            "effective_rgba",
            "properties",
        },
        "direct intrinsic appearance",
    )
    Expected = Request.Material
    RequireProof(
        Material["name"] == Expected.NameValue and Material["valid"] is True,
        "direct physical material name",
    )
    RequireProof(
        Appearance["name"] == Expected.NameValue + " Appearance",
        "direct active finish name",
    )
    Properties = ProofObject(Material["properties"], "direct physical properties")
    Label = PropertyValue(Properties, "physmat_Label", "String", True)
    RequireProof(
        Label == Expected.NameValue
        or (Label == "" and SavedLabel == (Material["id"], Expected.NameValue)),
        "direct physical material label",
    )
    Density = ProofFloat(
        PropertyValue(Properties, "structural_Density", "Float", True),
        "direct structural density",
    )
    RequireProof(Density.hex() == Expected.Density.hex(), "direct physical density")
    CheckFinish(Appearance, BodyValue, Request)
    CheckLinks(BodyValue, Scene, Material, Intrinsic, Appearance)
    CheckIntrinsic(Intrinsic, TargetColor)


# native intrinsic facts stay observable independently of the source model effective appearance
def CheckIntrinsic(
    Intrinsic: dict[str, object], TargetColor: tuple[int, int, int, int] | None
) -> None:
    _ = ProofText(Intrinsic["name"], "direct intrinsic finish name")
    RequireProof(Intrinsic["valid"] is True, "valid direct intrinsic finish")
    RequireProof(type(Intrinsic["isUsed"]) is bool, "direct intrinsic usage")
    RequireProof(
        type(Intrinsic["hasTexture"]) is bool, "direct intrinsic texture status"
    )
    _ = ProofFloat(Intrinsic["roughness"], "direct intrinsic roughness")
    Channels = ProofList(Intrinsic["effective_rgba"], 4, "direct intrinsic color")
    for Value in Channels:
        Channel = ProofFloat(Value, "direct intrinsic color")
        RequireProof(0.0 <= Channel <= 255.0, "direct intrinsic color range")
    Properties = ProofObject(Intrinsic["properties"], "direct intrinsic properties")
    if TargetColor is None:
        return
    RequireProof(
        Intrinsic["isUsed"] is False and Intrinsic["hasTexture"] is False,
        "direct target intrinsic traits",
    )
    Color = ProofList(
        PropertyValue(Properties, "opaque_albedo", "Color", True),
        4,
        "direct intrinsic albedo",
    )
    RequireProof(
        all(type(Value) is int for Value in Channels + Color)
        and tuple(Channels) == TargetColor
        and tuple(Color) == TargetColor,
        "direct target intrinsic color",
    )
