from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.FindSpanMat import (
    FindSpanMat,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
    ReadSpanAspect,
    RequireAsset,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)
from convert.adapters.Fusion.Native.Graph.GraphValues import TextValue
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset
from convert.Formats.Fusion.DocumentCodec.Reading.Materials.ResolveMatAsset import (
    ResolveMatAsset,
)


# only a structurally proven compatibility pair can account for extra saved material records
def ReadSpanAssets(Native: DocumentModel) -> SpanAssetView:
    Package, PhysicalRef, VisualRef = FindSpanMat(Native)
    Assets = {Asset.InstanceId: Asset for Asset in Package.Assets}
    if len(Assets) != len(Package.Assets) or Package.Resources is not None:
        raise ValueError(
            "Fusion span material has duplicate identities or external resources"
        )
    PhysicalId = TextValue(PhysicalRef["assetReference"])
    VisualId = TextValue(VisualRef["assetReference"])
    Physical = RequireAsset(Assets, PhysicalId, "physicalmaterial")
    if ResolveMatAsset(Package, PhysicalId) != Physical:
        raise ValueError("Fusion span physical material has an unsupported alias")
    Structural, Intrinsic = ReadSpanAspect(Physical, Assets)
    Active = ResolveMatAsset(Package, VisualId)
    if Active is None or Active.AssetRole != "materialappearance":
        raise ValueError("Fusion span body has no active typed appearance")
    Legacy = Assets[VisualId] if Active.InstanceId != VisualId else None
    Referenced = {
        Physical.InstanceId,
        Structural.InstanceId,
        Intrinsic.InstanceId,
        Active.InstanceId,
    }
    if Legacy is not None:
        if (
            Active.InstanceId != VisualId + "_Post2015"
            or Legacy.SchemaName != "GenericSchema"
            or Legacy.DefinitionId != "Generic"
            or Legacy.AssetRole != "materialappearance"
            or Legacy.InstanceId in Referenced
        ):
            raise ValueError(
                "Fusion span appearance alias has unsupported identity or role"
            )
        Referenced.add(Legacy.InstanceId)
    elif Active.InstanceId != Intrinsic.InstanceId:
        raise ValueError("Fusion span body appearance is an independent override")
    if Assets.keys() != Referenced:
        raise ValueError("Fusion span material package contains unrelated assets")
    for Asset in Package.Assets:
        CheckAssetLinks(Asset, Physical.InstanceId)
    return SpanAssetView(
        Package, Physical, Structural, Intrinsic, Active, Legacy, PhysicalRef, VisualRef
    )


# only exact structural and intrinsic links are qualified for this resource free material
def CheckAssetLinks(Asset: MaterialAsset, PhysicalId: str) -> None:
    Definitions = AssetFields(Asset.Definitions)
    Properties = AssetFields(Asset.Properties)
    if any(Field.Connections is not None for Field in Definitions.values()) or any(
        Field.Connections is not None
        and (Asset.InstanceId != PhysicalId or Field.FieldName != "physmat_aspects")
        for Field in Properties.values()
    ):
        raise ValueError("Fusion span material has an unsupported connected property")
