from collections.abc import Callable

from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Config.AnnotationData import ReadAnnoHelper
from convert.adapters.solidworks.Config.Detail import (
    ReadCharFormat,
    ReadDetailNames,
    ReadShortNames,
)
from convert.adapters.solidworks.Container.ArchiveCheck import RequireArch


# frame boundaries require the absent datum and indicator collections to be validated
def ReadTolFrame(Cursor: ArchiveCursor, ReadNull: Callable[[], object]) -> None:
    _ = Cursor.ReadText()
    for _ in range(2):
        _ = Cursor.ReadValue("<B")
        ReadDetailNames(Cursor, 2)
    for _ in range(6):
        ReadShortNames(Cursor)
    _ = Cursor.ReadValue("<2i")
    RequireArch(Cursor.ReadValue("<H"), (0,), "tolerance frame without datum records")
    _ = ReadNull()
    _ = ReadNull()
    RequireArch(Cursor.ReadCount(), 0, "empty tolerance indicator list")


# tolerance presentation must advance the same shared cursor as its nullable children
def ReadTolData(Cursor: ArchiveCursor, ReadNull: Callable[[], object]) -> None:
    for _ in range(Cursor.ReadCount()):
        ReadTolFrame(Cursor, ReadNull)
    _ = Cursor.ReadValue("<2i")
    _ = Cursor.ReadText()
    _ = Cursor.ReadValue("<4BiB")
    for _ in range(2):
        ReadDetailNames(Cursor, 2)
        _ = Cursor.ReadValue("<B")
    _ = Cursor.ReadText()
    _ = Cursor.ReadValue("<4B")
    ReadCharFormat(Cursor)
    ReadAnnoHelper(Cursor)
    _ = Cursor.ReadValue("<6B")
