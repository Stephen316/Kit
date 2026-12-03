from convert.adapters.Fusion.Native.Circular.CircleShape import CircleShape
from convert.adapters.Fusion.Native.Circular.DualSnapshots.CheckDualSnaps import (
    CheckDualSnaps,
)
from convert.adapters.Fusion.Native.Circular.DualSnapshots.ReadSnapRoles import (
    ReadSnapRoles,
)
from convert.adapters.Fusion.Native.Circular.Snapshots.SnapAccess import SnapEntity
from convert.adapters.Fusion.Native.Graph.ExtrudeContext import ExtrudeContext
from convert.adapters.Fusion.Native.Graph.NativeGraph import NativeGraph
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel
from interchange.geometry.Models.Transform import Transform


# the saved profile alone carries placement bookkeeping and its solved geometry is already in world space
def CheckOffsetSave(
    Model: DocumentModel,
    Graph: NativeGraph,
    Context: ExtrudeContext,
    Shape: CircleShape,
    LiveState: GeometryState,
    Snapshot: GeometryState,
    Frame: Transform,
) -> None:
    for Index, RoleName in ReadSnapRoles(Snapshot):
        BodyValue = SnapEntity(Snapshot, Index, BodyNode)
        if (BodyValue.TransformRef != -1) != (RoleName == "profile"):
            raise ValueError(
                "Native offset snapshot has unsupported placement ownership"
            )
    CheckDualSnaps(Model, Graph, Context, Shape, LiveState, Frame)
