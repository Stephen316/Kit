from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas
from convert.Formats.Fusion.DocumentCodec.Materials.ReadMatValue import ReadMatValue
from convert.Formats.Fusion.DocumentCodec.Materials.SchemaFacts import SchemaFacts
from convert.Formats.Fusion.DocumentCodec.Materials.SchemaFields import SchemaFields
from convert.Formats.Fusion.MaterialCodec.Models.PropertyValue import KMaterialValue
from convert.Formats.Fusion.MaterialCodec.Package.Model.SchemaNode import SchemaNode
from convert.Formats.Fusion.MaterialCodec.Package.Model.MaterialPackage import (
    MaterialPackage,
)
from convert.Formats.Fusion.MaterialCodec.Package.SchemaModels import SchemaModels


# metadata and texture defaults retain their declared wire text outside the scalar authoring subset
def SchemaDefault(Field: SchemaNode) -> KMaterialValue:
    if Field.TagName in ("TextureURI", "ui", "implementation"):
        return dict(Field.Attributes).get("val", "")
    return ReadMatValue(Field)


# typed schema layout and defaults can be compared independently of native xml formatting
def CheckMatSchema(
    Actual: MaterialPackage, Expected: MaterialPackage, Legacy: bool
) -> None:
    ActualSchemas = {Value.SchemaName: Value for Value in SchemaModels(Actual.Schemas)}
    Wanted = {Value.SchemaName: Value for Value in SchemaModels(Expected.Schemas)}
    Extras: set[str] = {"GenericSchema", "RenderMaterialSchema"} if Legacy else set()
    if (
        ActualSchemas.keys() - Wanted.keys() != Extras
        or not Wanted.keys() <= ActualSchemas.keys()
    ):
        raise ValueError("Fusion span material package has extra or missing schemas")
    ActualRoots = IndexSchemas(Actual.Schemas)
    ExpectedRoots = IndexSchemas(Expected.Schemas)
    for NameValue, Schema in Wanted.items():
        CheckSpanShape(ActualSchemas[NameValue], Schema, "material schema wire layout")
        CheckSpanShape(
            SchemaFacts(ActualRoots[NameValue]),
            SchemaFacts(ExpectedRoots[NameValue]),
            "material schema role",
        )
        ActualFields = SchemaFields(NameValue, ActualRoots)
        WantedFields = SchemaFields(NameValue, ExpectedRoots)
        CheckSpanShape(
            {
                FieldName: SchemaDefault(Field)
                for FieldName, Field in ActualFields.items()
            },
            {
                FieldName: SchemaDefault(Field)
                for FieldName, Field in WantedFields.items()
            },
            "material schema defaults",
        )
