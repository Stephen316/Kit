from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Container.Format import (
    KContentTypesStream,
    KRelationshipsStream,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.NativeXml import (
    EmitNativeXml,
    KOfficeNs,
    KPackageNs,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.SectionMembers import (
    KCustomXml,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.SummaryMembers import (
    KApplicationXml,
    KCoreXml,
)

# package type names distinguish metadata and relationship records
KPackageMime = "application/vnd.openxmlformats-package"

# office application metadata follows the extended part s normal mime root
KOfficeMime = "application/vnd.openxmlformats-officedocument"

# the relationship index is defined by the standalone part metadata roles
KRelationships = (
    (KApplicationXml, 3, KOfficeNs, "extended-properties"),
    (KCoreXml, 2, KPackageNs, "metadata/core-properties"),
    (KCustomXml, 4, KOfficeNs, "custom-properties"),
)


# regenerate the package manifest from the scoped member names and their native owner types
def BuildPartTypes() -> bytes:
    RootValue = Element("Types", {"xmlns": KPackageNs + "/content-types"})
    _ = SubElement(
        RootValue,
        "Default",
        Extension="rels",
        ContentType=KPackageMime + ".relationships+xml",
    )
    _ = SubElement(
        RootValue,
        "Default",
        Extension="xml",
        ContentType=KOfficeMime + ".extended-properties+xml",
    )
    for PartName, MimeName in (
        (KCoreXml, KPackageMime + ".core-properties+xml"),
        (KCustomXml, KOfficeMime + ".custom-properties+xml"),
    ):
        _ = SubElement(
            RootValue, "Override", PartName="/" + PartName, ContentType=MimeName
        )
    return EmitNativeXml(RootValue, Standalone=False)


# all three targets are emitted in the same part and acquire their known relationship slots
def BuildPartPkg() -> dict[str, bytes]:
    RootValue = Element("Relationships", {"xmlns": KPackageNs + "/relationships"})
    for PartPath, SlotId, Domain, OwnerKind in KRelationships:
        _ = SubElement(
            RootValue,
            "Relationship",
            Id=f"rId{SlotId}",
            Type=f"{Domain}/relationships/{OwnerKind}",
            Target=PartPath,
        )
    return {
        KContentTypesStream: BuildPartTypes(),
        KRelationshipsStream: EmitNativeXml(RootValue),
    }
