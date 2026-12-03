from convert.adapters.Fusion.Authoring.SpanMeasurement.CheckSpanCaps import (
    CheckSpanCaps,
)
from convert.adapters.Fusion.Native.Circular.DualSnapshots.BodyClosure import (
    BodyClosure,
)
from convert.adapters.Fusion.Native.Circular.DualSnapshots.ReadSnapRoles import (
    ReadSnapRoles,
)
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.Model.DocumentModel import DocumentModel


# solid cap bits must be owned by the solid while each separate sheet stays on the datum
def CheckSavedCaps(Model: DocumentModel, LowerCm: float, UpperCm: float) -> None:
    Snapshot = Model.Snapshots[0].Snapshot
    if not isinstance(Snapshot, GeometryState):
        raise ValueError("Fusion span proof requires a typed saved snapshot")
    for RootId, RoleName in ReadSnapRoles(Snapshot):
        Records = tuple(
            Snapshot.Entities[Identity] for Identity in BodyClosure(Snapshot, RootId)
        )
        if RoleName == "solid":
            CheckSpanCaps(Records, LowerCm, UpperCm, False)
            continue
        Sheets = tuple(
            (
                Record.PositionCm[2].hex()
                if isinstance(Record, PointNode)
                else Record.OriginCm[2].hex()
            )
            for Record in Records
            if isinstance(Record, (PlaneNode, EllipseNode, PointNode))
        )
        if Sheets != ((0.0).hex(),) * 3:
            raise ValueError(
                "Fusion span profile or sketch sheet leaves its exact datum"
            )
