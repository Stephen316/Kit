from collections.abc import Mapping
from json import dumps as DumpJson

from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.LifetimeRequests import (
    StageRequests,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckFinish import (
    PropertyValue,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckHistory import (
    CheckHistory,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckDirBox import (
    CheckDirBox,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckLiveMat import (
    CheckLiveMat,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import (
    KSpanStages,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofValues import (
    ProofInt,
    ProofList,
    ProofMap,
    ProofObject,
    ProofText,
    RequireProof,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.StageData import (
    StageData,
)
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.SpanRequest import (
    SpanRequest,
)


# each receipt mode compares native phases to the independently expected driver state
def CheckDirectLive(
    Lifetimes: Mapping[str, StageData],
    Requests: tuple[SpanRequest, SpanRequest, SpanRequest],
    Labels: tuple[tuple[str, str], tuple[str, str]],
) -> None:
    RequireProof(set(Lifetimes) == set(KSpanStages), "direct native lifetime inventory")
    ControlLabels: dict[str, tuple[str, str]] = {
        "ControlBefore": Labels[0],
        "ControlAfter": Labels[1],
    }
    RoleFacts: dict[str, str] = {}
    for StageName in KSpanStages:
        Stage = Lifetimes[StageName]
        State, Edited = StageRequests(StageName, Requests)
        Label = ControlLabels.get(StageName)
        Phases = {"opened", "rebuilt"}
        if Label is not None:
            Phases.add("authored")
        if Edited is not None:
            Phases.update(("edited", "restored"))
        RequireProof(
            set(Stage.Observations) == Phases, f"{StageName} direct native phases"
        )
        for Phase, RawValue in Stage.Observations.items():
            Current = Edited if Phase == "edited" and Edited is not None else State
            try:
                Active, Physical, Identity = ReadDirectState(RawValue, Current, Label)
                RoleMode = "control" if Label is not None else "candidate"
                IdentityScope = StageName if Label is not None else RoleMode
                RequireProof(
                    RoleFacts.setdefault("active", Active) == Active,
                    "exact direct active finish parity",
                )
                RequireProof(
                    RoleFacts.setdefault(RoleMode, Physical) == Physical,
                    "exact direct physical and intrinsic parity",
                )
                RequireProof(
                    RoleFacts.setdefault(IdentityScope + " ids", Identity) == Identity,
                    "direct live asset identity continuity",
                )
            except ValueError as Error:
                raise ValueError(f"{StageName} {Phase}: {Error}") from Error


# validate the raw shape and independently derive driver geometry history and material evidence
def ReadDirectState(
    RawValue: object, Request: SpanRequest, Label: tuple[str, str] | None
) -> tuple[str, str, str]:
    Fields = {
        "bodies",
        "parameters",
        "timeline",
        "sketches",
        "profiles",
        "parametric",
        "user_parameter_count",
        "literal_measurement",
        "native_scene",
        "frozen_finish_inventory_comparison",
        "public_scope_checks",
        "independent_geometry_channels",
        "auxiliary_binary64_comparison",
        "full_direct_modern_checks",
    }
    if Label is not None:
        Fields.add("independently_copied_native_stock_material")
    Observed = ProofMap(RawValue, Fields, "direct native observation")
    Scene = ProofMap(
        Observed["native_scene"],
        {
            "document_display_name",
            "root_component_name",
            "parameter_created_by",
            "feature_parameter_bindings",
            "feature_name",
            "feature_body_names",
            "body_appearance_source",
            "face_appearances",
            "physical_material",
            "appearance_inheritance",
            "document_appearance_inventory",
            "document_material_inventory",
            "appearance",
        },
        "direct native scene",
    )
    _ = ProofText(Scene["document_display_name"], "direct open document name")
    _ = ProofText(Scene["root_component_name"], "direct root component name")
    BodyValue = ReadSolid(Observed["bodies"], Request.BodyName)
    CheckHistory(Observed, Scene, Request)
    CheckDirBox(Observed, Request)
    TargetColor = (255, 255, 255, 255) if Label is None else None
    CheckLiveMat(BodyValue, Scene, Request, Label, TargetColor)
    Material = ProofObject(Scene["physical_material"], "direct physical material")
    Active = ProofObject(Scene["appearance"], "direct active finish")
    Intrinsic = ProofObject(Material["intrinsic_appearance"], "direct intrinsic finish")
    if Label is None:
        RequireProof(
            Intrinsic["name"] == Request.Material.NameValue + " Intrinsic",
            "direct generated intrinsic finish name",
        )
    else:
        CheckStock(Observed, Material, Intrinsic, Label)
    Physical = {
        "name": Material["name"],
        "valid": Material["valid"],
        "properties": Material["properties"],
        "intrinsic_appearance": FinishFields(Intrinsic),
    }
    return (
        DumpJson(FinishFields(Active), sort_keys=True, allow_nan=False),
        DumpJson(Physical, sort_keys=True, allow_nan=False),
        DumpJson([Material["id"], Active["id"], Intrinsic["id"]], allow_nan=False),
    )


# a direct body must satisfy the literal solid and expected boundary topology observations
def ReadSolid(Value: object, NameValue: str) -> dict[str, object]:
    (RawBody,) = ProofList(Value, 1, "direct result body")
    BodyValue = ProofMap(
        RawBody,
        {
            "name",
            "solid",
            "volume_cm3",
            "area_cm2",
            "center_cm",
            "min_cm",
            "max_cm",
            "faces",
            "edges",
            "vertices",
            "surface_types",
            "material",
            "appearance",
            "mass_kg",
            "density_kg_per_cm3",
            "appearance_rgba",
        },
        "direct result body",
    )
    RequireProof(
        BodyValue["name"] == NameValue and BodyValue["solid"] is True,
        "direct solid body identity",
    )
    Counts = tuple(
        ProofInt(BodyValue[Field], Field) for Field in ("faces", "edges", "vertices")
    )
    Surfaces = ProofList(BodyValue["surface_types"], 3, "direct body surface types")
    RequireProof(
        Counts == (3, 2, 2)
        and sorted(ProofInt(Entry, "direct body surface type") for Entry in Surfaces)
        == [0, 0, 1],
        "direct body topology",
    )
    return BodyValue


# stock controls keep their own native intrinsic and bind the archived physical name to that owner
def CheckStock(
    Observed: dict[str, object],
    Material: dict[str, object],
    Intrinsic: dict[str, object],
    Label: tuple[str, str],
) -> None:
    Stock = ProofMap(
        Observed["independently_copied_native_stock_material"],
        {"source_library", "source_material", "control_intrinsic_contract"},
        "direct independent stock source",
    )
    RequireProof(
        Stock["source_library"] == "Fusion Material Library"
        and Stock["source_material"] == "ABS Plastic"
        and Intrinsic["name"] == "ABS (White)"
        and Intrinsic["isUsed"] is False
        and Intrinsic["hasTexture"] is False,
        "direct independent stock intrinsic",
    )
    Properties = ProofObject(
        Material["properties"], "direct control physical properties"
    )
    RequireProof(
        (Material["id"], Material["name"]) == Label
        and PropertyValue(Properties, "physmat_Label", "String", True) == "",
        "direct archived control label binding",
    )


# role local identity is checked separately so exact properties keep every remaining field
def FinishFields(Record: dict[str, object]) -> dict[str, object]:
    return {
        NameValue: Value for NameValue, Value in Record.items() if NameValue != "id"
    }
