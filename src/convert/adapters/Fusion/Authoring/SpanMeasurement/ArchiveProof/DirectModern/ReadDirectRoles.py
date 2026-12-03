from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.FindSpanMat import (
    FindSpanMat,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    ReadSpanAspect,
    RequireAsset,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAssets import (
    CheckAssetLinks,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)
from convert.adapters.Fusion.Native.Graph.GraphValues import TextValue
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.DocumentCodec.Reading.Materials.ResolveMatAsset import (
    ResolveMatAsset,
)


# separate modern roles must resolve through the body manager and the selected physical material
def ReadDirectRoles(Native: DocumentModel) -> SpanAssetView:
    Package, PhysicalRef, VisualRef = FindSpanMat(Native)
    Assets = {Asset.InstanceId: Asset for Asset in Package.Assets}
    if len(Assets) != len(Package.Assets) or Package.Resources is not None:
        raise ValueError(
            "Fusion direct finish package contains duplicate or external assets"
        )
    PhysicalId = TextValue(PhysicalRef["assetReference"])
    VisualId = TextValue(VisualRef["assetReference"])
    Physical = RequireAsset(Assets, PhysicalId, "physicalmaterial")
    if ResolveMatAsset(Package, PhysicalId) != Physical:
        raise ValueError(
            "Fusion direct finish physical binding resolves through an alias"
        )
    Structural, Intrinsic = ReadSpanAspect(Physical, Assets)
    Active = ResolveMatAsset(Package, VisualId)
    if Active is None or Active.AssetRole != "materialappearance":
        raise ValueError("Fusion direct finish body has no active typed appearance")
    if (
        Physical.SchemaName != "PhysMatSchema"
        or Structural.SchemaName != "StructuralBasicSchema"
        or Intrinsic.SchemaName != "PrismOpaqueSchema"
        or Active.SchemaName != "PrismOpaqueSchema"
    ):
        raise ValueError(
            "Fusion direct finish requires basic physical and modern opaque roles"
        )
    Selected = (Physical, Structural, Intrinsic, Active)
    if len({Asset.InstanceId for Asset in Selected}) != len(Selected) or len(
        {Asset.DefinitionId for Asset in Selected}
    ) != len(Selected):
        raise ValueError(
            "Fusion direct finish requires separate instance and definition owners"
        )
    Legacy = ReadDirectAlias(Assets, Selected, VisualId)
    for Asset in Package.Assets:
        CheckAssetLinks(Asset, PhysicalId)
    return SpanAssetView(
        Package, Physical, Structural, Intrinsic, Active, Legacy, PhysicalRef, VisualRef
    )


# a compatibility row must be the sole extra asset and may only point to the active appearance
def ReadDirectAlias(
    Assets: dict[str, MaterialAsset], Selected: tuple[MaterialAsset, ...], VisualId: str
) -> MaterialAsset | None:
    Referenced = {Asset.InstanceId for Asset in Selected}
    Active = Selected[-1]
    Legacy = None
    if VisualId != Active.InstanceId:
        Legacy = RequireAsset(Assets, VisualId, "materialappearance")
        if (
            Active.InstanceId != VisualId + "_Post2015"
            or Legacy.SchemaName != "GenericSchema"
            or Legacy.DefinitionId != "Generic"
            or VisualId in Referenced
        ):
            raise ValueError(
                "Fusion direct finish has an unsupported active compatibility route"
            )
        Referenced.add(VisualId)
    if Assets.keys() != Referenced:
        raise ValueError("Fusion direct finish package has unowned assets")
    return Legacy
