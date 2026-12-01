from interchange.document.Models.DocumentModel import CadDocument
from interchange.document.Models.DocumentWalk import WalkDocuments
from interchange.geometry.Models.Sketch import Sketch

from convert.adapters.registry.ArchivePlaneProof import ProveSupports


# sketch custody metadata can survive source format relabeling and embedded document walks
def HasSwSupport(Document: CadDocument, Value: Sketch) -> bool:
    return (
        Document.source.format_id.casefold() == "solidworks.sldprt"
        or (
            Value.provenance is not None
            and Value.provenance.adapter.casefold() == "solidworks.sldprt"
        )
        or "support_plane_native_id" in Value.attributes
        or "support_plane_source" in Value.attributes
        or "unframed_support_plane_native_id" in Value.attributes
    )


# reparse an archived owner only when the legacy support path cannot qualify the sketch
def MissingSupports(Document: CadDocument) -> tuple[str, ...]:
    from convert.adapters.solidworks.Core.Native import KRefSupportSource
    from convert.adapters.solidworks.Core.OrdinaryRead import KArchiveSupport

    NeedsProof = tuple(
        Value
        for Value in Document.sketches
        if HasSwSupport(Document, Value)
        and (
            Value.attributes.get("support_plane_source") != KRefSupportSource
            or Value.attributes.get("unframed_support_plane_native_id") is not None
        )
    )
    Candidates = tuple(
        Value
        for Value in NeedsProof
        if Value.attributes.get("support_plane_source") == KArchiveSupport
        and Value.attributes.get("unframed_support_plane_native_id") is None
    )
    Proven = ProveSupports(Document, Candidates) if Candidates else frozenset[str]()
    return tuple(
        f"{Document.source.path}: {Value.id}"
        for Value in NeedsProof
        if Value.id not in Proven
    )


# ambiguous support evidence cannot choose an editable sketch plane for the target
def CheckSupports(Document: CadDocument) -> None:
    Findings = sorted(
        {
            Value
            for PartValue in WalkDocuments(Document)
            for Value in MissingSupports(PartValue)
        }
    )
    if Findings:
        raise ValueError(
            "unqualified SOLIDWORKS sketch support references: " + "; ".join(Findings)
        )
