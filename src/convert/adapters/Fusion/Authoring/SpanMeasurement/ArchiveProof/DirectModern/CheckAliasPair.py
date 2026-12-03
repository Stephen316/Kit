from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanAssets import (
    CheckAliasTone,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.ReadDirectRoles import (
    ReadDirectRoles,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import (
    ReadSpanProof,
)
from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas


# paired saved aliases witness stable typed fields without supplying values to the writer
def CheckAliasPair(
    FirstSave: bytes, FirstSha: str, SecondSave: bytes, SecondSha: str
) -> None:
    if FirstSha == SecondSha:
        raise ValueError("Fusion direct alias pair requires distinct saved archives")
    First = ReadDirectRoles(ReadSpanProof(FirstSave, FirstSha))
    Second = ReadDirectRoles(ReadSpanProof(SecondSave, SecondSha))
    FirstAlias, SecondAlias = First.Legacy, Second.Legacy
    if FirstAlias is None or SecondAlias is None:
        raise ValueError("Fusion direct alias pair requires two owned aliases")
    CheckAliasTone(First)
    CheckAliasTone(Second)
    FirstSchema = IndexSchemas(First.Package.Schemas)
    SecondSchema = IndexSchemas(Second.Package.Schemas)
    for NameValue in ("GenericSchema", "RenderMaterialSchema"):
        CheckSpanShape(
            FirstSchema[NameValue], SecondSchema[NameValue], "direct alias schema pair"
        )
    FirstProps = AssetFields(FirstAlias.Properties)
    SecondProps = AssetFields(SecondAlias.Properties)
    del FirstProps["generic_diffuse"]
    del SecondProps["generic_diffuse"]
    CheckSpanShape(
        (AssetFields(FirstAlias.Definitions), FirstProps),
        (AssetFields(SecondAlias.Definitions), SecondProps),
        "direct alias noncolor fields",
    )
