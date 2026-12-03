from json import dumps as DumpJson

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofInt,
    ProofList,
    ProofMap,
    ProofObject,
    ProofText,
    RequireProof,
)


# the native intrinsic observer has an extra editability field absent from the display observer
def IntrinsicProps(Value: object) -> dict[str, object]:
    Properties = ProofObject(Value, "intrinsic appearance properties")
    Result: dict[str, object] = {}
    for NameValue, Entry in Properties.items():
        Property = dict(
            ProofMap(Entry, {"name", "object_type", "read_only", "value"}, NameValue)
        )
        RequireProof(Property.pop("read_only") is False, "editable intrinsic property")
        Result[NameValue] = Property
    return Result


# visible body and all faces must resolve to the physical material intrinsic finish
def CheckInherited(
    BodyValue: dict[str, object],
    Scene: dict[str, object],
    Material: dict[str, object],
    Appearance: dict[str, object],
) -> None:
    FinishId = ProofText(Appearance["id"], "body appearance identity")
    MaterialId = ProofText(Material["id"], "body material identity")
    FinishLink = {"id": FinishId, "name": Appearance["name"]}
    RequireProof(
        BodyValue["material"] == {"id": MaterialId, "name": Material["name"]},
        "native body material reciprocity",
    )
    RequireProof(
        BodyValue["appearance"] == FinishLink, "native body finish reciprocity"
    )
    RequireProof(
        ProofInt(Scene["body_appearance_source"], "body appearance source") == 0,
        "native material appearance inheritance",
    )
    Links = ProofMap(
        Scene["appearance_inheritance"],
        {
            "body_linked_appearance_id",
            "physical_intrinsic_appearance_id",
            "same_native_appearance_id",
        },
        "appearance inheritance",
    )
    RequireProof(
        Links["body_linked_appearance_id"] == FinishId
        and Links["physical_intrinsic_appearance_id"] == FinishId
        and Links["same_native_appearance_id"] is True,
        "intrinsic appearance identity",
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
        "intrinsic material appearance",
    )
    RequireProof(
        Intrinsic["id"] == FinishId
        and Intrinsic["name"] == Appearance["name"]
        and Intrinsic["valid"] is True,
        "valid intrinsic appearance",
    )
    RequireProof(
        Intrinsic["hasTexture"] is False and Intrinsic["isUsed"] is True,
        "intrinsic appearance traits",
    )
    RequireProof(
        DumpJson(Intrinsic["effective_rgba"], allow_nan=False)
        == DumpJson(Appearance["effective_rgba"], allow_nan=False)
        and DumpJson(
            IntrinsicProps(Intrinsic["properties"]), sort_keys=True, allow_nan=False
        )
        == DumpJson(Appearance["properties"], sort_keys=True, allow_nan=False),
        "intrinsic and visible appearance equality",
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
        "appearance traits",
    )
    RequireProof(
        ProofFloat(Intrinsic["roughness"], "intrinsic roughness").hex()
        == ProofFloat(Traits["roughness"], "effective roughness").hex(),
        "intrinsic roughness reciprocity",
    )
    SurfaceTypes: list[int] = []
    for Value in ProofList(
        Scene["face_appearances"], 3, "inherited native face appearances"
    ):
        FaceValue = ProofMap(
            Value, {"surface_type", "appearance", "source"}, "face appearance"
        )
        RequireProof(
            FaceValue["appearance"] == FinishLink
            and ProofInt(FaceValue["source"], "face appearance source") == 0,
            "inherited native face appearance",
        )
        SurfaceTypes.append(
            ProofInt(FaceValue["surface_type"], "appearance surface type")
        )
    RequireProof(sorted(SurfaceTypes) == [0, 0, 1], "inherited native face topology")
