from dataclasses import replace as ReplaceValue

from convert.Formats.Fusion.DocumentCodec.Materials.BuildMaterial import SchemaClosure
from convert.Formats.Fusion.DocumentCodec.Materials.Model.MaterialSpec import (
    MaterialSpec,
)
from convert.Formats.Fusion.DocumentCodec.Materials.VisualValue import MakeVisualValue
from convert.Formats.Fusion.DocumentCodec.Model.AuthorState import AuthorState
from convert.Formats.Fusion.DocumentCodec.PartFeatures.SpanAuthoring.Materials.BuildBodyFinish import (
    BuildBodyFinish,
)
from convert.Formats.Fusion.MaterialCodec.Package.MakePackage import MakePackage
from convert.Formats.Fusion.MaterialCodec.Package.Model.SchemaNode import SchemaNode


# the body and material manager select the new active appearance without changing physical aspects
def StageFinishMut(
    Author: AuthorState, Effective: MaterialSpec, Schemas: tuple[SchemaNode, ...]
) -> None:
    Material = Author.Materials
    if Material is None:
        raise ValueError("Direct modern span requires a generated physical material")
    Identity = Material.Identity
    Active = BuildBodyFinish(Effective, Identity, Schemas)
    Assets = (*Material.Package.Assets, Active)
    Package = MakePackage(
        Identity.PackageId,
        Identity.AssetId,
        Material.Package.RootCore.Created,
        SchemaClosure(tuple(Asset.SchemaName for Asset in Assets), Schemas),
        Assets,
    )
    Author.Materials = ReplaceValue(Material, Package=Package)
    Author.Change(
        "body",
        visualMaterial=MakeVisualValue(
            Author, Effective.Color, (Active.InstanceId, Active.DefinitionId)
        ),
    )
    Author.Change("protein", VisualMaterialAssetReferences=[Active.InstanceId])
