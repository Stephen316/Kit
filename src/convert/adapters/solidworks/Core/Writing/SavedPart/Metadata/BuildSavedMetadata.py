from struct import pack as PackValue

from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.BinaryMembers import (
    BuildPartBinary,
    KPackageLicense,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.OpenTimeMember import (
    BuildOpenTime,
    KOpenTimeXml,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.PackageMembers import (
    BuildPartPkg,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.SectionMembers import (
    BuildEmptyXml,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.SummaryMembers import (
    BuildSummaries,
)


# tree equality and exact native grammar checks disallow loss of any unsupported source metadata
def BuildSavedMeta(
    Archive: SldprtArchive, LinkValue: NativeLink
) -> tuple[dict[str, bytes], str]:
    Members, AuthorName = BuildSummaries(Archive)
    Members.update(BuildEmptyXml())
    Members.update(BuildPartPkg())
    Members.update(BuildPartBinary(Archive, LinkValue))
    Members[KOpenTimeXml] = BuildOpenTime(Archive.require(KOpenTimeXml))
    Members[KPackageLicense] = PackValue("<I", 4)
    if any(
        Archive.require(MemberName) != MemberData
        for MemberName, MemberData in Members.items()
    ):
        raise ValueError(
            "the saved part has metadata outside the supported native shape"
        )
    return Members, AuthorName
