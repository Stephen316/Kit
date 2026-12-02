from convert.adapters.solidworks.Container.Definition import ArchiveWriter
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ContentIndex import (
    ContentIndex,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)


# all maps contain one entry keyed by the actual saved configuration
def WriteContentKey(Writer: ArchiveWriter, NameValue: str) -> None:
    Writer.i32(1)
    Writer.string(NameValue)


# both single body maps independently retain the configured output atom
def WriteBodyMaps(Writer: ArchiveWriter, NameValue: str, Content: ContentIndex) -> None:
    WriteContentKey(Writer, NameValue)
    Writer.i32(1)
    Writer.u32(1)
    Writer.i32(Content.AtomId)
    Writer.string(Content.BodyName)
    WriteContentKey(Writer, NameValue)
    Writer.i32(1)
    Writer.i32(1)
    Writer.i32(Content.AtomId)
    Writer.i32(int(Content.Visible))


# the initial maps are generated from the same material and active configuration owners
def WriteHeaderMaps(
    Writer: ArchiveWriter, PartValue: IndexIdentity, Content: ContentIndex
) -> None:
    Writer.BeginObject("moBCModeInfo_c", 1)
    Writer.string("")
    Writer.u32(PartValue.Created)
    Writer.string("")
    Writer.i32(0)
    Writer.u16(0)
    WriteContentKey(Writer, PartValue.ConfigName)
    Writer.string(Content.MaterialName)
    WriteContentKey(Writer, PartValue.ConfigName)
    Writer.string(Content.MaterialId)
    WriteContentKey(Writer, PartValue.ConfigName)
    Writer.i32(0)
    Writer.string(PartValue.ConfigName)
    Writer.BeginObject("su_CStringArray", 0)
    Writer.u16(0)
    Writer.u32(PartValue.Updated)
    WriteContentKey(Writer, PartValue.ConfigName)
    Writer.string("")
    for UnitValue in Content.Units:
        Writer.i32(UnitValue)
