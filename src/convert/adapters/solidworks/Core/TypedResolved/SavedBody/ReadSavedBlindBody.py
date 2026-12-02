from collections.abc import Mapping
from dataclasses import dataclass as DataClass

from convert.Geometry.Parasolid import DecodeBrepModel, DecodePartData, NativeId
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Partition.CheckXmtAttrs import CheckXmtAttrs
from convert.adapters.solidworks.Archive.Partition.CheckXmtGraph import CheckXmtGraph
from convert.adapters.solidworks.Archive.Partition.ReadActiveNodes import (
    ReadActiveNodes,
)
from convert.adapters.solidworks.Archive.Partition.ReadHistMarks import ReadHistMarks
from convert.adapters.solidworks.Archive.Partition.RequireXmt import RequireXmt
from convert.adapters.solidworks.Archive.Partition.WalkXmtChain import WalkXmtChain
from convert.adapters.solidworks.Archive.Partition.XmtNode import XmtNode
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.CheckBodyTags import (
    CheckBodyTags,
)
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadBodyAttrs import (
    ReadBodyAttrs,
)
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadBodyFaces import (
    ReadBodyFaces,
)
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadMgrAtom import (
    ReadMgrAtom,
)
from convert.adapters.solidworks.Core.TypedResolved.SavedBody.ReadOutputAtom import (
    ReadOutputAtom,
)
from interchange.brep.Topology.BrepModel import BrepModel
from interchange.Records.RecordProvenance import ProvenanceSpan


# the reader can expose the saved body link only after both native owners corroborate it
@DataClass(frozen=True, slots=True)
class SavedBlindBody:
    FeatureId: int
    AtomId: int
    KernelId: int
    Spans: tuple[ProvenanceSpan, ...]


# a complete world can still contain detached bodies or alternate representations
def ReadWorldBody(Nodes: Mapping[int, XmtNode]) -> XmtNode:
    World = RequireXmt(Nodes, 1, 101)
    BodyIds = WalkXmtChain(
        Nodes, World.Integer("body"), 12, OwnerField="owner", OwnerValue=1
    )
    if len(BodyIds) != 1 or set(BodyIds) != {
        NodeValue.IndexValue
        for NodeValue in Nodes.values()
        if NodeValue.KindValue == 12
    }:
        raise ValueError("the active native world has no unique owned body")
    BodyValue = Nodes[BodyIds[0]]
    if BodyValue.Integer("body_type") != 1 or any(
        BodyValue.Integer(FieldName)
        for FieldName in ("child", "ref_instance", "lattice", "mesh", "polyline")
    ):
        raise ValueError("the active body has an unsupported representation")
    return BodyValue


# both cached and analytical reads require the unique configured atom and actual boss output
def ReadSavedAtom(LinkValue: NativeLink, BossValue: ArchiveNode) -> ArchiveNode:
    if any(
        not Report.get("completed")
        or Report.get("missing_schemas")
        or Report.get("provisional_schemas")
        for Report in (
            LinkValue.ConfigValue.ReportValue,
            LinkValue.ResolvedValue.ReportValue,
        )
    ):
        raise ValueError("saved blind body requires complete typed source grammar")
    Owners = tuple(
        RootValue
        for RootValue in LinkValue.ResolvedValue.RootsValue
        if RootValue is not None and RootValue.ClassValue.NameValue == "moExtrusion_c"
    )
    if len(Owners) != 1 or Owners[0] is not BossValue:
        raise ValueError("saved blind body has no unique extrusion root")
    AtomValue = ReadMgrAtom(LinkValue)
    if ReadOutputAtom(BossValue) is not AtomValue:
        raise ValueError(
            "the selected extrusion output is a different configured body atom"
        )
    FeatureId = NativeNodeId(BossValue)
    AtomId = AtomValue.FieldsValue.get("f140")
    Producer = AtomValue.FieldsValue.get("f12c")
    Modifier = AtomValue.FieldsValue.get("f130")
    if (
        type(AtomId) is not int
        or AtomId <= 0
        or type(Producer) is not int
        or type(Modifier) is not int
        or Producer != FeatureId
        or Modifier != FeatureId
    ):
        raise ValueError("the configured body atom does not identify its actual boss")
    return AtomValue


# exact kernel face identities join the complete body to the selected neutral cache
def ReadSavedBody(
    Archive: SldprtArchive,
    LinkValue: NativeLink,
    BossValue: ArchiveNode,
    Sides: int,
) -> tuple[SavedBlindBody, BrepModel]:
    AtomValue = ReadSavedAtom(LinkValue, BossValue)
    FeatureId = NativeNodeId(BossValue)
    Start, EndOffset = AtomValue.StartOffset, AtomValue.EndOffset
    Stream = LinkValue.ConfigName + "-Partition"
    Source = Archive.require(Stream)
    Payloads = DecodePartData(Source, Stream)
    if tuple(Value.kind for Value in Payloads) != ("partition", "deltas"):
        raise ValueError(
            "saved blind body requires one active and one rollback payload"
        )
    Nodes = ReadActiveNodes(Payloads[0].data)
    CheckXmtGraph(Nodes)
    _ = ReadHistMarks(Payloads[1].data, Nodes)
    BodyValue = ReadWorldBody(Nodes)
    CheckXmtAttrs(Nodes, BodyValue)
    CheckBodyTags(AtomValue, FeatureId, Nodes, ReadBodyAttrs(Nodes, BodyValue))
    Faces = ReadBodyFaces(Nodes, BodyValue, Sides + 2)
    if set(Faces) != {
        NodeValue.IndexValue
        for NodeValue in Nodes.values()
        if NodeValue.KindValue == 14
    }:
        raise ValueError("saved blind body does not own every active face")
    Geometry = DecodeBrepModel(Payloads[0].data)
    if (
        Start is None
        or EndOffset is None
        or not 0 <= Start < EndOffset <= len(Archive.require(LinkValue.ConfigName))
        or Geometry is None
        or {FaceValue.id for FaceValue in Geometry.faces}
        != {NativeId("face", Index + 1) for Index in Faces}
    ):
        raise ValueError(
            "saved blind body has no exact archive span or decoded face roster"
        )
    AtomId = AtomValue.FieldsValue["f140"]
    if type(AtomId) is not int:
        raise ValueError("saved blind body has no typed atom scalar")
    return (
        SavedBlindBody(
            FeatureId,
            AtomId,
            BodyValue.IndexValue,
            (
                ProvenanceSpan(
                    LinkValue.ConfigName,
                    Start,
                    EndOffset - Start,
                    "typed-native-body-atom",
                ),
                ProvenanceSpan(Stream, 0, len(Source), "native-body-partition"),
            ),
        ),
        Geometry,
    )
