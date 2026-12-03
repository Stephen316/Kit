from dataclasses import replace as ReplaceValue

from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanAsset import (
    AssetFields,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)
from convert.Formats.Fusion.MaterialCodec.Models.AssetLinks import AssetLinks
from convert.Formats.Fusion.MaterialCodec.Models.MaterialAsset import MaterialAsset


# only relation fields already proved by the typed body and owner graph can be relabeled
def ExactAsset(
    Actual: MaterialAsset, Expected: MaterialAsset, WithAspects: bool = False
) -> None:
    Properties = AssetFields(Actual.Properties)
    Wanted = AssetFields(Expected.Properties)
    if WithAspects:
        Aspect = Properties["physmat_aspects"]
        Properties[Aspect.FieldName] = ReplaceValue(
            Aspect, Connections=AssetLinks(True, ("structural", "appearance"))
        )
        Aspect = Wanted["physmat_aspects"]
        Wanted[Aspect.FieldName] = ReplaceValue(
            Aspect, Connections=AssetLinks(True, ("structural", "appearance"))
        )
    CheckSpanShape(
        (
            Actual.SchemaName,
            Actual.DefinitionId,
            Actual.AssetRole,
            AssetFields(Actual.Definitions),
            Properties,
        ),
        (
            Expected.SchemaName,
            Expected.DefinitionId,
            Expected.AssetRole,
            AssetFields(Expected.Definitions),
            Wanted,
        ),
        "body bound material asset",
    )


# strict comparison verifies the saved appearance pair and every typed finish value
def CheckMatValues(Actual: SpanAssetView, Expected: SpanAssetView) -> None:
    ExactAsset(Actual.Physical, Expected.Physical, True)
    ExactAsset(Actual.Structural, Expected.Structural)
    ExactAsset(Actual.Intrinsic, Expected.Intrinsic)
    ExactAsset(Actual.Active, Actual.Intrinsic)
    for ActualRef, Wanted in (
        (Actual.PhysicalFields, Expected.PhysicalFields),
        (Actual.VisualFields, Expected.VisualFields),
    ):
        CheckSpanShape(
            {
                FieldName: Value
                for FieldName, Value in ActualRef.items()
                if FieldName not in ("assetReference", "ProteinAssetManager")
            },
            {
                FieldName: Value
                for FieldName, Value in Wanted.items()
                if FieldName not in ("assetReference", "ProteinAssetManager")
            },
            "physical or visual body material reference",
        )
