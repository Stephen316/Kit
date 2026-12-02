from convert.adapters.solidworks.Container.Definition import ArchiveWriter
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ContentHead import (
    KContentFlags,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ContentIndex import (
    ContentIndex,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.WriteContentMap import (
    WriteBodyMaps,
    WriteHeaderMaps,
    WriteContentKey,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)


# the binary content member emits fresh objects and single entry maps rather than retaining source bytes
def BuildContent(PartValue: IndexIdentity, Content: ContentIndex) -> bytes:
    Writer = ArchiveWriter()
    WriteHeaderMaps(Writer, PartValue, Content)
    WriteBodyMaps(Writer, PartValue.ConfigName, Content)
    Writer.u32(PartValue.UpdateStamp)
    WriteContentKey(Writer, PartValue.ConfigName)
    Writer.u32(KContentFlags)
    WriteContentKey(Writer, PartValue.ConfigName)
    Writer.f64(-1.0)
    for _ in range(2):
        WriteContentKey(Writer, PartValue.ConfigName)
        Writer.i32(0)
    return Writer.Build()
