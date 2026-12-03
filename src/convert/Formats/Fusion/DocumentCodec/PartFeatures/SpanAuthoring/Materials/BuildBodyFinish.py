from uuid import UUID as ParseUuid, uuid5 as NameUuid

from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatAsset import BuildMatAsset
from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import (
    IndexSchemas,
    MakeFamily,
)
from convert.Formats.Fusion.DocumentCodec.Materials.MatProperties import FinishProps
from convert.Formats.Fusion.DocumentCodec.Materials.Model.MaterialIds import MaterialIds
from convert.Formats.Fusion.DocumentCodec.Materials.Model.MaterialSpec import (
    MaterialSpec,
)
from convert.Formats.Fusion.DocumentCodec.Materials.PlanMaterial import FinishSchema
from convert.Formats.Fusion.DocumentCodec.Materials.SchemaFields import SchemaFields
from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset
from convert.Formats.Fusion.MaterialCodec.Models.PropertyValue import PropertyValue
from convert.Formats.Fusion.MaterialCodec.Package.Model.SchemaNode import SchemaNode
from convert.Formats.Fusion.MaterialCodec.Package.SchemaModels import SchemaModels


# the body finish needs its own definition and instance within the generated library
def BuildBodyFinish(
    Effective: MaterialSpec, Identity: MaterialIds, Schemas: tuple[SchemaNode, ...]
) -> MaterialAsset:
    Indexed = IndexSchemas(Schemas)
    SchemaName, FinishLocal = FinishSchema(Effective.Finish, Indexed)
    Properties = FinishProps(Effective, SchemaFields(SchemaName, Indexed), FinishLocal)
    Namespace = ParseUuid(Identity.PackageId)
    Family = MakeFamily(
        SchemaName,
        str(NameUuid(Namespace, "kit:fusion:direct-body-appearance:instance")),
        str(NameUuid(Namespace, "kit:fusion:direct-body-appearance:definition")),
        Effective.NameValue + " Appearance",
        (PropertyValue("AssetLibID", Identity.LibraryId), *Properties),
        Indexed,
    )
    return BuildMatAsset(Family, Indexed, SchemaModels(Schemas))
