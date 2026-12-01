from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.Sketch import Sketch
from interchange.geometry.Models.SupportPlane import SupportPlane

from convert.adapters.registry.ReadArchiveSupport import ReadSupport


# compare the full referenced frame and require one principal datum at each boundary
def IsPlaneMatch(
    Document: CadDocument, Value: Sketch, Fresh: tuple[SupportPlane, ...]
) -> bool:
    Actual = tuple(
        Plane for Plane in Document.support_planes if Plane.id == Value.support_plane_id
    )
    return (
        len(Actual) == 1
        and Actual[0].attributes.get("principal") is True
        and Actual[0].provenance is not None
        and Actual[0].support_selection_id is None
        and Actual[0].offset_parameter_id is None
        and Actual
        == tuple(Plane for Plane in Fresh if Plane.id == Value.support_plane_id)
    )


# reparse the selected archive once and admit only proven rectangle support identities
def ProveSupports(
    Document: CadDocument, Candidates: tuple[Sketch, ...]
) -> frozenset[str]:
    from convert.adapters.solidworks.Core.Adapter import (
        FeatureSpan,
        PlaneId,
        Planes,
        SketchId,
    )
    from convert.adapters.solidworks.Core.OrdinaryRead import KArchiveSupport

    Model = ReadSupport(Document)
    if Model is None:
        return frozenset()
    Fresh = Planes(Model, {Value.id for Value in Document.parameters})
    return frozenset(
        Value.id
        for Value in Candidates
        for Native in Model.sketches
        if Native.rectangle is not None
        and Native.support_source == KArchiveSupport
        and Native.unframed_support_plane_id is None
        and Native.support_plane is not None
        and Native.support_plane.plane_object_id == Native.support_plane_id
        and sum(
            SketchValue.object_id == Native.object_id for SketchValue in Model.sketches
        )
        == 1
        and Value.id == SketchId(Native.object_id)
        and sum(SketchValue.id == Value.id for SketchValue in Document.sketches) == 1
        and Value.name == Native.name
        and Value.provenance == FeatureSpan(Native)
        and Value.attributes.get("native_object_id") == Native.object_id
        and Value.attributes.get("support_plane_native_id") == Native.support_plane_id
        and Value.support_plane_id == PlaneId(Native.support_plane_id)
        and IsPlaneMatch(Document, Value, Fresh)
    )
