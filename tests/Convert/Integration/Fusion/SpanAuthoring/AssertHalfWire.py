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


# inspect native geometry separately from the projected graph to retain exact driver station bits
def AssertHalfWire(Payload: bytes, Stations: tuple[str, ...]) -> None:
    Native = ReadDocument(Payload)
    (Solid,) = Native.Bodies
    (Saved,) = Native.Snapshots
    assert isinstance(Solid.History, JournalModel)
    assert isinstance(Saved.Snapshot, GeometryState)
    AssertHalfCaps(Solid.History.Entities, Stations)
    State = Saved.Snapshot
    Roots = {RoleText: Index for Index, RoleText in ReadSnapRoles(State)}
    assert set(Roots) == {"solid", "profile", "sketch"}
    for RoleText, Index in Roots.items():
        Records = tuple(State.Entities[Entry] for Entry in BodyClosure(State, Index))
        AssertHalfCaps(Records, Stations if RoleText == "solid" else ("0x0.0p+0",))


# planes circles and seam points each preserve both signed cap stations or the single sheet datum
def AssertHalfCaps(
    Records: tuple[KJournalEntity, ...], Stations: tuple[str, ...]
) -> None:
    for Carrier in (PlaneNode, EllipseNode, PointNode):
        Actual = tuple(
            (Entry.PositionCm if isinstance(Entry, PointNode) else Entry.OriginCm)[
                2
            ].hex()
            for Entry in Records
            if isinstance(Entry, Carrier)
        )
        assert sorted(Actual) == sorted(Stations)
