from json import dumps as DumpJson
from typing import cast as CastValue

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckInherited import (
    IntrinsicProps,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofInt,
    ProofList,
    ProofMap,
    ProofObject,
    ProofText,
    RequireProof,
)


# the native enum and its semantic name must both identify the body override role
def CheckSource(Value: object) -> None:
    Source = ProofMap(Value, {"name", "value"}, "direct body appearance source")
    RequireProof(
        ProofInt(Source["value"], "direct body appearance source") == 1
        and Source["name"] == "BodyAppearanceSource",
        "direct body appearance source",
    )


# native ids bind roles within one observation while archived ids use a separate namespace
def CheckLinks(
    BodyValue: dict[str, object],
    Scene: dict[str, object],
    Material: dict[str, object],
    Intrinsic: dict[str, object],
    Appearance: dict[str, object],
) -> None:
    PhysKey = ProofText(Material["id"], "direct physical material identity")
    ActiveKey = ProofText(Appearance["id"], "direct active finish identity")
    IntrinsicKey = ProofText(Intrinsic["id"], "direct intrinsic finish identity")
    PhysLink = {"id": PhysKey, "name": Material["name"]}
    ActiveLink = {"id": ActiveKey, "name": Appearance["name"]}
    RequireProof(BodyValue["material"] == PhysLink, "direct physical body link")
    RequireProof(BodyValue["appearance"] == ActiveLink, "direct visual body link")
    CheckSource(Scene["body_appearance_source"])
    Links = ProofMap(
        Scene["appearance_inheritance"],
        {
            "body_linked_appearance_id",
            "physical_intrinsic_appearance_id",
            "same_native_appearance_id",
        },
        "direct appearance ownership",
    )
    RequireProof(
        ActiveKey != IntrinsicKey
        and Links["body_linked_appearance_id"] == ActiveKey
        and Links["physical_intrinsic_appearance_id"] == IntrinsicKey
        and Links["same_native_appearance_id"] is False,
        "distinct direct appearance owners",
    )
    CheckInventory(
        Scene["document_material_inventory"],
        {**PhysLink, "intrinsic_appearance_id": IntrinsicKey},
        {"id", "name", "intrinsic_appearance_id"},
        "direct material registry",
    )
    CheckInventory(
        Scene["document_appearance_inventory"],
        {**ActiveLink, "used": True},
        {"id", "name", "used"},
        "direct appearance registry",
    )
    Surfaces: list[int] = []
    for Entry in ProofList(Scene["face_appearances"], 3, "direct face appearances"):
        FaceInfo = ProofObject(Entry, "direct face appearance")
        FinishKey = "finish" if "finish" in FaceInfo else "appearance_surface"
        RequireProof(
            FaceInfo.keys() == {"surface_type", "appearance", "source", FinishKey},
            "direct face fields",
        )
        CheckSource(FaceInfo["source"])
        RequireProof(
            FaceInfo["appearance"] == ActiveLink, "direct face finish ownership"
        )
        CheckFaceFinish(FaceInfo[FinishKey], Appearance)
        Surfaces.append(ProofInt(FaceInfo["surface_type"], "direct face surface type"))
    RequireProof(sorted(Surfaces) == [0, 0, 1], "direct face topology")


# matching finish ids alone do not prove that the linked face uses the same visible properties
def CheckFaceFinish(Value: object, Appearance: dict[str, object]) -> None:
    FaceFinish = ProofMap(
        Value,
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
        "direct face finish",
    )
    Traits = ProofObject(Appearance["traits"], "direct finish traits")
    RequireProof(
        FaceFinish["id"] == Appearance["id"]
        and FaceFinish["name"] == Appearance["name"]
        and FaceFinish["valid"] is True
        and FaceFinish["isUsed"] is True
        and FaceFinish["hasTexture"] is False
        and DumpJson(FaceFinish["effective_rgba"], allow_nan=False)
        == DumpJson(Appearance["effective_rgba"], allow_nan=False)
        and DumpJson(FaceFinish["roughness"], allow_nan=False)
        == DumpJson(Traits["roughness"], allow_nan=False)
        and DumpJson(
            IntrinsicProps(FaceFinish["properties"]), sort_keys=True, allow_nan=False
        )
        == DumpJson(Appearance["properties"], sort_keys=True, allow_nan=False),
        "direct face finish properties",
    )


# document registries must resolve each selected owner without relying on inventory count
def CheckInventory(
    Value: object, Expected: dict[str, object], LinkKeys: set[str], Source: str
) -> None:
    RequireProof(isinstance(Value, list), Source)
    Records = CastValue(list[object], Value)
    Entries: dict[str, dict[str, object]] = {}
    for Entry in Records:
        Fields = ProofMap(Entry, LinkKeys, Source)
        Identity = ProofText(Fields["id"], Source)
        _ = ProofText(Fields["name"], Source)
        RequireProof(Identity not in Entries, Source)
        Entries[Identity] = Fields
    RequireProof(Entries.get(ProofText(Expected["id"], Source)) == Expected, Source)
