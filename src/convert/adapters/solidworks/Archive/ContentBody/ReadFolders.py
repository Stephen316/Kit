from dataclasses import dataclass as Dataclass

from convert.adapters.solidworks.Archive.Bodies.Reading.ReadBodyTextMut import (
    ReadBodyTextMut,
)
from convert.adapters.solidworks.Archive.ContentBody.ReadPrefix import CheckContentKey
from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from interchange.Records.RecordProvenance import ProvenanceSpan

# the body folder comes from the compatibility storage beside the ordinary part streams
KBodyFolderStream = "SwDocContentMgr/SwDocContentMgrInfo"


# both saved fields need separate source spans to preserve their actual ownership
@Dataclass(frozen=True, slots=True)
class BodyFolder:
    NameValue: str
    Visible: bool
    Spans: tuple[ProvenanceSpan, ...]


# body labels must retain the canonical framing needed by their exact source span
def ReadBodyNameMut(Cursor: ArchiveCursor) -> str:
    TextCursor = BinaryReader(Cursor.BlobValue, Cursor.Offset)
    TextValue = ReadBodyTextMut(TextCursor)
    NameValue = TextValue if isinstance(TextValue, str) else TextValue[1]
    _ = NameValue.encode("utf-8")
    RequireArch(bool(NameValue) and "\0" not in NameValue, True, "nonempty body name")
    Cursor.Offset = TextCursor.OffsetValue
    return NameValue


# the two folders must bind their name and visibility to the same resolved body atom
def ReadFolders(Cursor: ArchiveCursor, NameValue: str, AtomId: int) -> BodyFolder:
    CheckContentKey(Cursor, NameValue)
    RequireArch(Cursor.ReadInts("<iI"), (1, 1), "single body name with repeated count")
    Start = Cursor.Offset
    RequireArch(Cursor.ReadInts("<i"), (AtomId,), "body name owns the resolved atom")
    NameText = ReadBodyNameMut(Cursor)
    Label = ProvenanceSpan(
        KBodyFolderStream, Start, Cursor.Offset - Start, "body-folder-name"
    )
    CheckContentKey(Cursor, NameValue)
    RequireArch(
        Cursor.ReadInts("<2i"), (1, 1), "single body visibility with repeated count"
    )
    Start = Cursor.Offset
    OwnerId, Visible = Cursor.ReadInts("<2i")
    RequireArch(OwnerId, AtomId, "body visibility owns the resolved atom")
    RequireArch(Visible in (0, 1), True, "body visibility flag")
    State = ProvenanceSpan(
        KBodyFolderStream, Start, Cursor.Offset - Start, "body-folder-visibility"
    )
    return BodyFolder(NameText, bool(Visible), (Label, State))
