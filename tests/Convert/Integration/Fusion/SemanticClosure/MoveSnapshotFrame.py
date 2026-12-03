from dataclasses import replace as ReplaceData

from convert.Formats.Fusion.BrepCodec.Journal.Geometry.TransformNode import (
    TransformNode,
)
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument


# a translated transform must survive full archive serialization without changing the saved solid or driver graph
def MoveSavedFrame(Payload: bytes) -> bytes:
    Model = ReadDocument(Payload)
    (Snapshot,) = Model.Snapshots
    State = Snapshot.Snapshot
    assert isinstance(State, GeometryState)
    (Placement,) = (
        Entity for Entity in State.Entities if isinstance(Entity, TransformNode)
    )
    Moved = ReplaceData(Placement, TranslationCm=(0.1, 0.0, 0.0))
    Entities = tuple(
        Moved if Entity is Placement else Entity for Entity in State.Entities
    )
    Altered = ReplaceData(Snapshot, Snapshot=ReplaceData(State, Entities=Entities))
    return EmitParsed(ReplaceData(Model, Snapshots=(Altered,)))
