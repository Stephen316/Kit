from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue
from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckMatValues import (
    ExactAsset,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckActiveGuid import (
    CheckActiveGuid,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)
from convert.Formats.Fusion.EntityCodec.Model.ValueStruct import ValueStruct
from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset
from convert.Formats.Fusion.MaterialCodec.Models.PropertyValue import PropertyValue


# body definition and library fields must identify the assets selected by checked owner links
def CheckRoleRefs(RoleView: SpanAssetView) -> None:
    CommonFields = {
        "assetReference",
        "ProteinAssetManager",
        "libraryID",
        "name",
        "proteinMaterialID",
    }
    VisualFields = CommonFields | {
        "CustomizedColor",
        "UseCustomizedColor",
        "proteinMaterialRotation",
        "proteinMaterialScale",
    }
    if (
        RoleView.PhysicalFields.keys() != CommonFields
        or RoleView.VisualFields.keys() != VisualFields
        or not isinstance(RoleView.VisualFields["CustomizedColor"], ValueStruct)
    ):
        raise ValueError(
            "Fusion direct finish binding has an incompatible typed field inventory"
        )
    LibraryId = RoleView.PhysicalFields["libraryID"]
    Physical = RoleView.Physical
    Active = RoleView.Active
    if (
        RoleView.PhysicalFields["proteinMaterialID"] != Physical.DefinitionId
        or RoleView.VisualFields["proteinMaterialID"] != Active.DefinitionId
        or not isinstance(LibraryId, str)
        or not LibraryId
        or RoleView.VisualFields["libraryID"] != LibraryId
    ):
        raise ValueError(
            "Fusion direct finish has inconsistent material definition bindings"
        )
    for Asset in (Physical, RoleView.Structural, RoleView.Intrinsic, Active):
        CheckSpanShape(
            AssetFields(Asset.Properties).get("AssetLibID"),
            PropertyValue("AssetLibID", LibraryId),
            "direct finish library owner",
        )


# exact comparison keeps every established typed role while recording separately rewritten metadata
def CheckRoles(
    Actual: SpanAssetView, Candidate: SpanAssetView, Color: ColorValue | None
) -> frozenset[str]:
    CheckRoleRefs(Candidate)
    CheckRoleRefs(Actual)
    CheckSpanShape(
        Actual.Physical.InstanceId,
        Candidate.Physical.InstanceId,
        "direct physical instance",
    )
    ExactAsset(Actual.Physical, Candidate.Physical, True)
    ExactAsset(Actual.Structural, Candidate.Structural)
    ExactAsset(Actual.Intrinsic, Candidate.Intrinsic)
    if (
        Actual.Legacy is None
        and Actual.Active.InstanceId != Candidate.Active.InstanceId
    ):
        raise ValueError(
            "Fusion direct finish has an unexplained direct reference rewrite"
        )
    Unresolved = HasVersionShift(Actual.Active, Candidate.Active, Color)
    if Unresolved and Actual.Legacy is None:
        raise ValueError("Fusion direct finish has unexplained active version change")
    return frozenset({"active_version_guid"}) if Unresolved else frozenset()


# native opaque color edits replace only the requested active scalar field
def HasVersionShift(
    Actual: MaterialAsset, Candidate: MaterialAsset, Color: ColorValue | None
) -> bool:
    ActualDefs = AssetFields(Actual.Definitions)
    CandidateDefs = AssetFields(Candidate.Definitions)
    ActualGuid = ActualDefs.pop("VersionGUID", None)
    CandidateGuid = CandidateDefs.pop("VersionGUID", None)
    CheckActiveGuid(CandidateGuid, ActualGuid, Candidate.DefinitionId)
    ExpectedProps = AssetFields(Candidate.Properties)
    if "opaque_albedo" not in ExpectedProps:
        raise ValueError("Fusion direct finish requires an opaque active color")
    if Color is not None:
        ExpectedProps["opaque_albedo"] = PropertyValue("opaque_albedo", Color)
    CheckSpanShape(
        (
            Actual.SchemaName,
            Actual.DefinitionId,
            Actual.AssetRole,
            ActualDefs,
            AssetFields(Actual.Properties),
        ),
        (
            Candidate.SchemaName,
            Candidate.DefinitionId,
            Candidate.AssetRole,
            CandidateDefs,
            ExpectedProps,
        ),
        "direct active finish asset",
    )
    return ActualGuid != CandidateGuid
