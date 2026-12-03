from json import dumps as DumpJson

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckFinish import (
    CheckFinish,
    PropertyValue,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckInherited import (
    CheckInherited,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofFloat,
    ProofMap,
    ProofObject,
    RequireProof,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# preserve every observed property across independent lifetimes while ignoring only proved local identities
def CheckAssets(
    BodyValue: dict[str, object],
    Scene: dict[str, object],
    Request: SpanRequest,
) -> str:
    Material = ProofMap(
        Scene["physical_material"],
        {"id", "name", "valid", "properties", "intrinsic_appearance"},
        "native material",
    )
    Appearance = ProofMap(
        Scene["appearance"],
        {"id", "name", "effective_rgba", "properties", "traits"},
        "native appearance",
    )
    Expected = Request.Material
    RequireProof(
        Material["name"] == Expected.NameValue and Material["valid"] is True,
        "native custom physical material",
    )
    RequireProof(
        Appearance["name"] == Expected.NameValue + " Appearance",
        "native custom finish name",
    )
    Properties = ProofObject(Material["properties"], "native material properties")
    Density = ProofFloat(
        PropertyValue(Properties, "structural_Density", "Float", True),
        "structural density",
    )
    RequireProof(
        Density.hex() == Expected.Density.hex(), "exact native physical density"
    )
    RequireProof(
        PropertyValue(Properties, "physmat_Label", "String", True)
        == Expected.NameValue,
        "native material label",
    )
    CheckFinish(Appearance, BodyValue, Request)
    CheckInherited(BodyValue, Scene, Material, Appearance)
    RequireProof(
        Scene["document_material_inventory"]
        == [
            {
                "id": Material["id"],
                "name": Material["name"],
                "intrinsic_appearance_id": Appearance["id"],
            }
        ],
        "native material inventory",
    )
    RequireProof(
        DumpJson(Scene["document_appearance_inventory"], sort_keys=True)
        == DumpJson(
            [
                {
                    "id": Appearance["id"],
                    "name": Appearance["name"],
                    "used": True,
                }
            ],
            sort_keys=True,
        ),
        "native appearance inventory",
    )
    return DumpJson(
        [Properties, Appearance["properties"], Appearance["traits"]],
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
