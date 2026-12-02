from xml.etree.ElementTree import Element, SubElement

from defusedxml.ElementTree import tostring as DumpXml

from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.PropertyNames import (
    KUserPropertyFormat,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.InfoSchema import (
    KInfoNames,
    KDictionaryOrder,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.InfoValues import (
    KInfoNamespace,
    ReadInfoValues,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.NativeXml import (
    KStandaloneXml,
    KVariantNs,
)


# a record encodes the scalar variant chosen by its native property id
def AddInfoProperty(
    Section: Element, SlotId: int, PropName: str, KindValue: str, Value: str
) -> None:
    RowValue = SubElement(Section, "property", name=PropName, pid=str(SlotId))
    setattr(SubElement(RowValue, "vt:" + KindValue), "text", Value)


# the documented dictionary ordering keeps required aliases tied to their property ids
def AddInfoAliases(Section: Element) -> None:
    _ = SubElement(Section, "propertyNameDictionaryElement", name="", pid="0")
    for SlotId in KDictionaryOrder:
        PropName = KInfoNames[SlotId - 3]
        _ = SubElement(
            Section, "propertyNameDictionaryElement", name=PropName, pid=str(SlotId)
        )
        if SlotId < 18:
            AliasName = f"{PropName}({PropName.removeprefix('SW-')})"
            _ = SubElement(
                Section,
                "propertyNameDictionaryElement",
                name=AliasName,
                pid=str(SlotId),
            )


# generate the information document through the native schema and validated source values
def EmitInformation(Values: dict[str, str | int]) -> bytes:
    RootValue = Element("Properties", {"xmlns": KInfoNamespace, "xmlns:vt": KVariantNs})
    Section = SubElement(
        RootValue,
        "propertySection",
        xmlns="",
        name="UserDefinedProperties",
        fmtid=KUserPropertyFormat,
    )
    AddInfoProperty(Section, 1, "", "i2", "65001")
    for SlotId, (NameValue, Scalar) in enumerate(Values.items(), start=3):
        AddInfoProperty(
            Section, SlotId, NameValue, "lpstr" if SlotId < 18 else "i4", str(Scalar)
        )
    AddInfoAliases(Section)
    BodyValue: bytes = DumpXml(RootValue, encoding="utf-8", short_empty_elements=False)
    return KStandaloneXml.encode("ascii") + b"\r\n" + BodyValue + b"\r\n"


# unsupported source aliases and independent document metadata must never disappear during writing
def BuildInfoMember(BufferValue: bytes, ConfigName: str, AuthorName: str) -> bytes:
    Values = ReadInfoValues(BufferValue, KInfoNames)
    if (
        Values["SW-Configuration Name"] != ConfigName
        or Values["SW-Last Saved By"] != AuthorName
        or Values["SW-HasDesignTable"] != 0
        or Values["V_WorldOrientation"] != 1
    ):
        raise ValueError(
            "the saved information conflicts with its document or configuration"
        )
    Generated = EmitInformation(Values)
    if BufferValue != Generated:
        raise ValueError(
            "the saved information has unsupported aliases or presentation values"
        )
    return Generated
