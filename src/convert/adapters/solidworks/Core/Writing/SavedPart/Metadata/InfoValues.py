from xml.etree.ElementTree import Element

from convert.adapters.solidworks.Core.Properties.ReadPropRoot import ReadPropRoot
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.NativeXml import (
    KOfficeNs,
    KVariantNs,
)

# document information has a separate scope from standard core properties
KInfoXml = "docProps/ISolidWorksInformation.xml"

# the information schema identifies the saved property section by its exact root
KInfoNamespace = KOfficeNs + "/SolidworksInformation-properties"


# every information row has one scalar whose native integer width or text role is fixed
def ReadInfoScalar(RowValue: Element, SlotId: int, PropName: str) -> str | int:
    (Scalar,) = RowValue
    IsString = SlotId < 18
    TypeName = "lpstr" if IsString else "i4"
    if (
        RowValue.attrib != {"name": PropName, "pid": str(SlotId)}
        or Scalar.tag != f"{{{KVariantNs}}}{TypeName}"
        or len(Scalar)
        or Scalar.attrib
    ):
        raise ValueError("the saved information has an unsupported property row")
    TextValue = Scalar.text or ""
    if IsString:
        return TextValue
    Number = int(TextValue)
    if not -(1 << 31) <= Number < (1 << 31) or str(Number) != TextValue:
        raise ValueError("the saved information scalar is outside its native domain")
    return Number


# read the known row sequence while leaving dictionary validation to regenerated schema comparison
def ReadInfoValues(
    BufferValue: bytes, FieldNames: tuple[str, ...]
) -> dict[str, str | int]:
    RootValue = ReadPropRoot(BufferValue)
    (Section,) = RootValue
    if (
        RootValue.tag != f"{{{KInfoNamespace}}}Properties"
        or Section.tag != "propertySection"
    ):
        raise ValueError("the saved information lacks its standalone native scope")
    Codepage, *RowValues = Section.findall("property")
    if Codepage.attrib != {"name": "", "pid": "1"} or len(RowValues) != len(FieldNames):
        raise ValueError("the saved information has an unsupported property roster")
    return {
        MemberName: ReadInfoScalar(RowValue, SlotId, MemberName)
        for SlotId, (RowValue, MemberName) in enumerate(
            zip(RowValues, FieldNames, strict=True), start=3
        )
    }
