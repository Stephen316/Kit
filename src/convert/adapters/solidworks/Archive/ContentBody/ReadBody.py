from convert.adapters.solidworks.Archive.ContentBody.ReadFolders import (
    BodyFolder,
    ReadFolders,
)
from convert.adapters.solidworks.Archive.ContentBody.ReadPrefix import (
    CheckContentKey,
    ReadPrefix,
)
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor


# a matching folder is authoritative only when the entire ordinary archive member closes
def ReadBody(BlobValue: bytes, NameValue: str, AtomId: int) -> BodyFolder | None:
    Cursor = ArchiveCursor(BlobValue, 0, 1, {}, {})
    try:
        ReadPrefix(Cursor, NameValue)
        State = ReadFolders(Cursor, NameValue, AtomId)
        _ = Cursor.ReadInts("<I")
        CheckContentKey(Cursor, NameValue)
        RequireArch(Cursor.ReadInts("<I"), (0x80400180,), "ordinary body content flags")
        CheckContentKey(Cursor, NameValue)
        RequireArch(Cursor.ReadPoint(1), (-1.0,), "unset content density")
        for _ in range(2):
            CheckContentKey(Cursor, NameValue)
            RequireArch(
                Cursor.ReadInts("<i"), (0,), "empty exploded and update entries"
            )
        RequireArch(
            (Cursor.Offset, Cursor.NextIndex),
            (len(BlobValue), 5),
            "complete body content member",
        )
    except ValueError:
        return None
    return State
