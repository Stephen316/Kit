from convert.adapters.Fusion.Native.Circular.DualSnapshots.BodyClosure import (
    BodyClosure,
)
from convert.adapters.Fusion.Native.Circular.DualSnapshots.ReadSnapRoles import (
    ReadSnapRoles,
)
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.JournalEntity import KJournalEntity
from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument


# live and saved physical caps must use the exact same unequal wire positions
def CheckSpanCaps(Payload: bytes) -> None:
    Native = ReadDocument(Payload)
    (Solid,) = Native.Bodies
    (Saved,) = Native.Snapshots
    assert isinstance(Solid.History, JournalModel) and isinstance(
        Saved.Snapshot, GeometryState
    )
    State = Saved.Snapshot
    Roots = {RoleText: Index for Index, RoleText in ReadSnapRoles(State)}
    assert set(Roots) == {"solid", "profile", "sketch"}
    CheckWireCaps(Solid.History.Entities)
    CheckWireCaps(
        tuple(State.Entities[Index] for Index in BodyClosure(State, Roots["solid"]))
    )


# each type independently preserves both cap coordinates without a numerical tolerance
def CheckWireCaps(Entities: tuple[KJournalEntity, ...]) -> None:
    Expected = sorted(("-0x1.9ee147ae147afp+1", "0x1.698c7e28240b8p+0"))
    assert (
        sorted(
            Value.OriginCm[2].hex()
            for Value in Entities
            if isinstance(Value, PlaneNode)
        )
        == Expected
    )
    assert (
        sorted(
            Value.OriginCm[2].hex()
            for Value in Entities
            if isinstance(Value, EllipseNode)
        )
        == Expected
    )
    assert (
        sorted(
            Value.PositionCm[2].hex()
            for Value in Entities
            if isinstance(Value, PointNode)
        )
        == Expected
    )
