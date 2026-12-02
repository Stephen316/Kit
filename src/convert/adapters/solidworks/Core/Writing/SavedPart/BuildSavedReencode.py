from convert.adapters.solidworks.Container.Container import BuildSldprt, SldprtArchive
from convert.adapters.solidworks.Container.Format import (
    DISPLAY_LISTS_STREAM as KDisplayLists,
    KPartitionStream,
)
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeLink import ReadNativeLink
from convert.adapters.solidworks.Core.Writing.SavedPart.CheckSavedReencode import (
    CheckSavedPart,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.BuildSavedIndices import (
    BuildSavedIndices,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.BuildSavedMetadata import (
    BuildSavedMeta,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.InformationMember import (
    BuildInfoMember,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.InfoValues import (
    KInfoXml,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.BuildSavedNative import (
    BuildSavedNative,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Sidecars.BuildSidecars import (
    BuildSidecars,
)

# the witnessed native profile rebuilds its physical partition and four derived presentation members
KDerivedMembers = frozenset(
    (
        KPartitionStream,
        "Contents/Config-0-LWDATA",
        KDisplayLists,
        "Preview",
        "PreviewPNG",
    )
)


# only the complete saved scope reaches the format constructor and public semantic verification
def BuildSavedPart(SourceData: bytes) -> bytes:
    Archive = SldprtArchive.FromBytes(SourceData)
    LinkValue = ReadNativeLink(Archive, 0, ReadSource=True)
    NativeMembers = BuildSavedNative(Archive, LinkValue)
    Members, AuthorName = BuildSavedMeta(Archive, LinkValue)
    IndexValue = BuildSavedIndices(Archive, LinkValue)
    Members.update(IndexValue.Members)
    Members.update(
        BuildSidecars(
            Archive,
            LinkValue,
            IndexValue.PartPath,
            IndexValue.DepthOwner,
            IndexValue.BossOwner,
        )
    )
    Members[KInfoXml] = BuildInfoMember(
        Archive.require(KInfoXml), IndexValue.ConfigName, AuthorName
    )
    Members.update(NativeMembers)
    if (
        len(Archive.records) != len(Archive.streams)
        or set(Archive.streams) != Members.keys() | KDerivedMembers
    ):
        raise ValueError("the saved part has unclassified archive member ownership")
    OutputData = BuildSldprt(Members, FormatVersion=4)
    CheckSavedPart(SourceData, OutputData)
    return OutputData
