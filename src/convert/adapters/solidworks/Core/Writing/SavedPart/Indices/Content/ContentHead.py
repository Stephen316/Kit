from dataclasses import dataclass as DataClass

from convert.adapters.solidworks.Archive.ContentBody.ReadPrefix import CheckContentKey
from convert.adapters.solidworks.Container.Archive import KDefinitionKind
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)

# the ordinary byte layout carries these separately witnessed native unit triples
KContentUnits = ((0, 4, 1), (3, 2, 3))

# one active configuration occupies the witnessed ordinary flag and density branches
KContentFlags = 0x80400180


# the same material labels and display units feed both compatibility and keyword indices
@DataClass(frozen=True, slots=True)
class ContentHead:
    MaterialName: str
    MaterialId: str
    Units: tuple[int, int, int]


# the compatibility header is bound to the same header clocks and configuration as feature xml
def ReadContentHead(Cursor: ArchiveCursor, PartValue: IndexIdentity) -> ContentHead:
    NameValue = PartValue.ConfigName
    _ = Cursor.TakePointer(("moBCModeInfo_c",), KDefinitionKind, CompactOnly=True)
    RequireArch(Cursor.ReadText(), "", "empty leading content label")
    RequireArch(
        Cursor.ReadInts("<I"),
        (PartValue.Created,),
        "content owns the header creation time",
    )
    RequireArch(Cursor.ReadText(), "", "empty compatibility content label")
    RequireArch(Cursor.ReadInts("<iH"), (0, 0), "ordinary part and empty list")
    CheckContentKey(Cursor, NameValue)
    Material = Cursor.ReadText()
    CheckContentKey(Cursor, NameValue)
    MatId = Cursor.ReadText()
    if not Material or not MatId or "\0" in Material or "\0" in MatId:
        raise ValueError("the saved content index lacks its material labels")
    CheckContentKey(Cursor, NameValue)
    RequireArch(Cursor.ReadInts("<i"), (0,), "single configuration index")
    RequireArch(Cursor.ReadText(), NameValue, "most recent saved configuration")
    _ = Cursor.TakePointer(
        ("su_CStringArray",), KDefinitionKind, SchemaValue=0, CompactOnly=True
    )
    RequireArch(Cursor.ReadInts("<H"), (0,), "empty saved external references")
    RequireArch(
        Cursor.ReadInts("<I"),
        (PartValue.Updated,),
        "content owns the header update time",
    )
    CheckContentKey(Cursor, NameValue)
    RequireArch(Cursor.ReadText(), "", "unparented ordinary configuration")
    Length, System, MassUnit = Cursor.ReadInts("<3i")
    Units = (Length, System, MassUnit)
    RequireArch(Units in KContentUnits, True, "measured ordinary content units")
    return ContentHead(Material, MatId, Units)
