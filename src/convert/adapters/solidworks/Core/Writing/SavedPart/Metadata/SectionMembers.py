from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.PropertyNames import (
    KConfigPropertyNamespace,
    KModelPropertyNamespace,
    KSummaryPropertyFormat,
    KUserPropertyFormat,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.NativeXml import (
    EmitNativeXml,
    KVariantNs,
)

# the part and its default configuration retain separate property scope members
KCustomXml = "docProps/custom.xml"

# configuration zero is the sole configuration admitted by this source writer
KConfigXml = "docProps/Config-0-Properties.xml"


# native property sections require a distinct scope even when their dictionaries are empty
def AddEmptySection(
    RootValue: Element,
    NameValue: str,
    FormatValue: str,
    RowValues: tuple[tuple[int, str, str], ...],
) -> None:
    Section = SubElement(
        RootValue, "propertySection", xmlns="", name=NameValue, fmtid=FormatValue
    )
    for RowId, KindValue, TextValue in RowValues:
        RowValue = SubElement(Section, "property", name="", pid=str(RowId), TypeID="0")
        setattr(SubElement(RowValue, "vt:" + KindValue), "text", TextValue)
    _ = SubElement(Section, "propertyNameDictionaryElement", name="", pid="0")


# each native section has a separately declared encoding and empty dictionary
def BuildEmptyXml() -> dict[str, bytes]:
    Codepage = (1, "i2", "65001")
    PartRoot = Element(
        "Properties", {"xmlns": KModelPropertyNamespace, "xmlns:vt": KVariantNs}
    )
    ConfigRoot = Element(
        "ConfigProperties", {"xmlns": KConfigPropertyNamespace, "xmlns:vt": KVariantNs}
    )
    AddEmptySection(
        PartRoot,
        "DocumentSummaryInformation",
        KSummaryPropertyFormat,
        (Codepage, (22, "bool", "No")),
    )
    AddEmptySection(
        ConfigRoot, "DocumentSummaryInformation", KSummaryPropertyFormat, ()
    )
    for RootValue in (PartRoot, ConfigRoot):
        AddEmptySection(
            RootValue, "UserDefinedProperties", KUserPropertyFormat, (Codepage,)
        )
    return {
        KCustomXml: EmitNativeXml(PartRoot, CompactTags=False),
        KConfigXml: EmitNativeXml(ConfigRoot, CompactTags=False),
    }
