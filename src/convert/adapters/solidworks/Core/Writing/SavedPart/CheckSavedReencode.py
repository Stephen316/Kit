from convert.adapters.solidworks.Core.Adapter import ReadSldprt
from interchange.document.Models.DocumentModel import CadDocument
from interchange.Features.FeatureBody import DesignBody
from interchange.Records.RecordTopology import TopologyCounts


# a source publication requires physical partition ownership while a regenerated file derives its body
def ReadSavedSolid(Document: CadDocument, *, RequirePartition: bool) -> DesignBody:
    if len(Document.bodies) != 1 or Document.brep is None:
        raise ValueError("the saved part requires one complete readable solid")
    (BodyValue,) = Document.bodies
    Spans = () if BodyValue.provenance is None else BodyValue.provenance.spans
    if RequirePartition and {SpanValue.record_kind for SpanValue in Spans} != {
        "typed-native-body-atom",
        "native-body-partition",
    }:
        raise ValueError(
            "the saved part requires its actual configured native body owner"
        )
    return BodyValue


# body identity and authored design records stay invariant across an unchanged source rewrite
def ReadBodyIntent(
    BodyValue: DesignBody,
) -> tuple[str, str, str, str | None, TopologyCounts]:
    return (
        BodyValue.id,
        BodyValue.name,
        BodyValue.final_feature_id,
        BodyValue.material_id,
        BodyValue.topology,
    )


# public design records prove that the typed source and regenerated source remain equivalent
def ReadPartIntent(Document: CadDocument) -> tuple[object, ...]:
    return (
        Document.configurations,
        Document.parameters,
        Document.support_planes,
        Document.sketches,
        Document.feature_timeline,
        Document.selections,
        Document.units,
        Document.materials,
    )


# the codec reads both archives using the same public strict adapter and checks preserved source semantics
def CheckSavedPart(SourceData: bytes, OutputData: bytes) -> None:
    SourceDoc = ReadSldprt(SourceData, IncludeTessellation=False)
    OutputDoc = ReadSldprt(OutputData, IncludeTessellation=False)
    SourceBody = ReadSavedSolid(SourceDoc, RequirePartition=True)
    OutputBody = ReadSavedSolid(OutputDoc, RequirePartition=False)
    if ReadPartIntent(SourceDoc) != ReadPartIntent(OutputDoc) or ReadBodyIntent(
        SourceBody
    ) != ReadBodyIntent(OutputBody):
        raise ValueError(
            "the regenerated saved part does not preserve its public source model"
        )
