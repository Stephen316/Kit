from convert.adapters.solidworks.Archive.ContentBody.ReadFolders import ReadFolders
from convert.adapters.solidworks.Archive.ContentBody.ReadPrefix import CheckContentKey
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ContentHead import (
    KContentFlags,
    ReadContentHead,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ContentIndex import (
    ContentIndex,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)


# the claimed content body is authoritative only when the whole native member closes
def CheckContentEnd(Cursor: ArchiveCursor, PartValue: IndexIdentity) -> None:
    RequireArch(
        Cursor.ReadInts("<I"),
        (PartValue.UpdateStamp,),
        "content owns the header update stamp",
    )
    CheckContentKey(Cursor, PartValue.ConfigName)
    RequireArch(Cursor.ReadInts("<I"), (KContentFlags,), "ordinary content flags")
    CheckContentKey(Cursor, PartValue.ConfigName)
    RequireArch(Cursor.ReadPoint(1), (-1.0,), "unset content density")
    for _ in range(2):
        CheckContentKey(Cursor, PartValue.ConfigName)
        RequireArch(Cursor.ReadInts("<i"), (0,), "no exploded view or update request")
    RequireArch(
        (Cursor.Offset, Cursor.NextIndex),
        (len(Cursor.BlobValue), 5),
        "complete content member",
    )


# both content folders must identify the retained native body and its actual visibility
def ReadContent(
    BlobValue: bytes, PartValue: IndexIdentity, AtomValue: ArchiveNode, BossName: str
) -> ContentIndex:
    AtomId = AtomValue.FieldsValue.get("f140")
    Visibility = AtomValue.FieldsValue.get("f170")
    if (
        type(AtomId) is not int
        or not 0 < AtomId <= 0x7FFFFFFF
        or type(Visibility) is not int
    ):
        raise ValueError("the saved content index requires its actual configured body")
    Cursor = ArchiveCursor(BlobValue, 0, 1, {}, {})
    HeadValue = ReadContentHead(Cursor, PartValue)
    BodyValue = ReadFolders(Cursor, PartValue.ConfigName, AtomId)
    RequireArch(BodyValue.NameValue, BossName, "content body and its producing Boss")
    RequireArch(
        BodyValue.Visible, Visibility == 0, "content visibility and its body atom"
    )
    CheckContentEnd(Cursor, PartValue)
    return ContentIndex(
        HeadValue.MaterialName,
        HeadValue.MaterialId,
        HeadValue.Units,
        AtomId,
        BodyValue.NameValue,
        BodyValue.Visible,
    )
