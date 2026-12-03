from uuid import UUID as UuidValue, uuid5 as MakeUuid

from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import (
    GeometryState,
)
from convert.Formats.Fusion.DocumentCodec.Model.AuthorState import AuthorState
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Design.PartNodes import PartScope


# passive snapshot identifiers keep tool profile and sketch attached to their own roots
def BindSpanSnap(Author: AuthorState, State: GeometryState) -> str:
    SolidId, ProfileId, SketchId = (
        Index
        for Index, Record in enumerate(State.Entities)
        if isinstance(Record, BodyNode)
    )
    PartId = MakeUuid(
        UuidValue(Author.AssetId),
        f"kit:fusion:circular-span-snapshot:{Author.ComponentId}",
    )
    PartName = f"BREP.{PartId}.smb"
    for RoleName, RootId in (
        ("span_solid_cache", SolidId),
        ("span_profile_cache", ProfileId),
    ):
        Author.Allocate(
            RoleName,
            "ETCachedTopology",
            Fields={
                "cachedEntityId": RootId,
                "scope": PartScope(Author),
                "progenitor": None,
            },
        )
    Author.Change("cache_serializer", partName=PartName)
    Author.Change(
        "passive_ids",
        nextId=max(SolidId, ProfileId, SketchId) + 1,
        scanOrderIndex=[SolidId, ProfileId, SketchId],
        addressOfTopEntities=[0, 0, 0],
    )
    Author.Change("f1_tool", toolbodyCaches=[Author.Reference("span_solid_cache")])
    Author.Change("f1_region", caches=[Author.Reference("span_profile_cache")])
    Author.Change("f1_sketch", bodyId=SketchId)
    return f"Breps.BlobParts/{PartName}"
