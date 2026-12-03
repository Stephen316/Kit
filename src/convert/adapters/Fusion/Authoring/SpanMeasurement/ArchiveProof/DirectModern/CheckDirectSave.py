from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.CheckSpanAssets import (
    CheckAliasTone,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckDirectPkg import (
    CheckDirectPkg,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.HasCacheChange import (
    HasCacheChange,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.CheckRoles import (
    CheckRoles,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.ReadDirectRoles import (
    ReadDirectRoles,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.DirectModern.HasTextureState import (
    HasTextureState,
)
from convert.adapters.Fusion.Authoring.SpanMeasurement.ArchiveProof.ReadSpanProof import (
    ReadSpanProof,
)
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from convert.Formats.Fusion.MaterialCodec.Models.ColorValue import ColorValue


# cold comparison reports typed compatibility state separately from the active finish
def CheckDirectSave(
    Candidate: bytes,
    CandidateSha: str,
    Saved: bytes,
    SavedSha: str,
    *,
    EditedColor: ColorValue | None = None,
    StableDriver: bool = False,
) -> frozenset[str]:
    CandidateDoc = ReadSpanProof(Candidate, CandidateSha)
    Initial = ReadDirectRoles(CandidateDoc)
    if Initial.Legacy is not None or HasBodyMapping(CandidateDoc):
        raise ValueError(
            "Fusion direct finish candidate contains native compatibility records"
        )
    if CandidateSha == SavedSha:
        raise ValueError("Fusion direct finish save cannot reuse the prepared archive")
    SavedDoc = ReadSpanProof(Saved, SavedSha)
    Actual = ReadDirectRoles(SavedDoc)
    if (
        StableDriver
        and Actual.VisualFields["assetReference"]
        != Initial.VisualFields["assetReference"]
    ):
        raise ValueError("Fusion direct driver save changes the selected visual root")
    CheckDirectPkg(Actual, Initial)
    Pending = set(CheckRoles(Actual, Initial, EditedColor))
    if HasCacheChange(Actual, Initial):
        Pending.add("inactive_body_color_cache")
    if StableDriver and (EditedColor is not None or "active_version_guid" in Pending):
        raise ValueError("Fusion direct driver save changes active appearance version")
    if Actual.Legacy is not None:
        CheckAliasTone(Actual)
        Pending.add("legacy_appearance")
    if HasBodyMapping(SavedDoc):
        Pending.add("body_texture_mapping")
    return frozenset(Pending)


# procedural mappings carry separate native state and are never equated with the active color
def HasBodyMapping(Native: DocumentModel) -> bool:
    Graph = BuildGraph(Native)
    Context = SelectExtrusion(Graph)
    return HasTextureState(Graph, Context.BodyNode)
