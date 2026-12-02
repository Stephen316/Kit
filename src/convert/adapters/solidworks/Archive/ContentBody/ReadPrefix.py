from convert.adapters.solidworks.Container.Archive import KDefinitionKind
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor


# a compatibility map may supply body information only for the selected configuration
def CheckContentKey(Cursor: ArchiveCursor, NameValue: str) -> None:
    RequireArch(
        (Cursor.ReadCount(), Cursor.ReadText()),
        (1, NameValue),
        "one matching body content configuration",
    )


# preceding fields must establish the ordinary content owner before the body folders
def ReadPrefix(Cursor: ArchiveCursor, NameValue: str) -> None:
    _ = Cursor.TakePointer(("moBCModeInfo_c",), KDefinitionKind, CompactOnly=True)
    RequireArch(Cursor.ReadText(), "", "empty leading body content label")
    (Created,) = Cursor.ReadInts("<I")
    RequireArch(Cursor.ReadText(), "", "empty compatibility content label")
    RequireArch(Cursor.ReadInts("<iH"), (0, 0), "ordinary part and empty object list")
    for _ in range(2):
        CheckContentKey(Cursor, NameValue)
        Material = Cursor.ReadText()
        RequireArch(
            bool(Material) and "\0" not in Material, True, "framed material label"
        )
    CheckContentKey(Cursor, NameValue)
    RequireArch(Cursor.ReadInts("<i"), (0,), "ordinary configuration index")
    RequireArch(Cursor.ReadText(), NameValue, "most recent saved configuration")
    _ = Cursor.TakePointer(
        ("su_CStringArray",), KDefinitionKind, SchemaValue=0, CompactOnly=True
    )
    RequireArch(Cursor.ReadInts("<H"), (0,), "empty saved external references")
    (Updated,) = Cursor.ReadInts("<I")
    RequireArch(Created <= Updated, True, "ordered body content clocks")
    CheckContentKey(Cursor, NameValue)
    RequireArch(Cursor.ReadText(), "", "unparented ordinary configuration")
    RequireArch(
        Cursor.ReadInts("<3i") in ((0, 4, 1), (3, 2, 3)),
        True,
        "measured content unit triples",
    )
