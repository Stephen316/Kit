from convert.adapters.Fusion.Authoring.SpanAdmission.CheckSpanShape import (
    CheckSpanShape,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckMatSchema import (
    CheckMatSchema,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.SpanAssetView import (
    SpanAssetView,
)
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMaterial import SchemaClosure
from convert.Formats.Fusion.DocumentCodec.Materials.MaterialAssets import IndexSchemas


# the material package may declare exactly the closure of the assets it stores
def CheckDirectPkg(Actual: SpanAssetView, Candidate: SpanAssetView) -> None:
    for RoleView in (Candidate, Actual):
        Package = RoleView.Package
        Indexed = IndexSchemas(Package.Schemas)
        Closure = IndexSchemas(
            SchemaClosure(
                tuple(Asset.SchemaName for Asset in Package.Assets), Package.Schemas
            )
        )
        if Indexed.keys() != Closure.keys() or len(Indexed) != len(Package.Schemas):
            raise ValueError("Fusion direct finish material schema closure disagrees")
        CheckSpanShape(
            sorted(SchemaLink.LinkName for SchemaLink in Package.SchemaLinks),
            sorted(Indexed),
            "direct finish declared schema links",
        )
    CheckMatSchema(Actual.Package, Candidate.Package, Actual.Legacy is not None)
