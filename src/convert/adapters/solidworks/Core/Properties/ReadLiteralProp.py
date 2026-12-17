from xml.etree.ElementTree import Element

from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.ReadPropRows import (
    ReadPropRows,
)
from convert.adapters.solidworks.Core.Properties.ReadPropVariant import ReadPropVariant


# named values qualify only when their literal and evaluated representations agree without links or equations
def ReadLiteralProp(ItemValue: Element, IsConfig: bool) -> tuple[str, str]:
    AttributeNames = {"name", "pid", "IsEquation", "TypeID"}
    if (
        set(ItemValue.attrib) != AttributeNames
        or ItemValue.get("IsEquation") != "False"
        or ItemValue.get("TypeID") != "0"
    ):
        raise ValueError("part property requires ordinary literal unlinked text")
    VariantValues = list(ItemValue)
    if len(VariantValues) not in ((1, 2) if IsConfig else (2,)):
        raise ValueError("part property has an unqualified evaluated value layout")
    TextValue = ReadPropVariant(VariantValues[0], "lpstr")
    if len(VariantValues) == 2:
        EvaluatedValue = VariantValues[1]
        HasBadOwner = EvaluatedValue.tag != "FPVals" or bool(EvaluatedValue.attrib)
        if HasBadOwner or len(EvaluatedValue) != 1:
            raise ValueError("part property has an unsupported evaluated owner")
        if ReadPropVariant(EvaluatedValue[0], "lpstr") != TextValue:
            raise ValueError("part property evaluated value differs from its literal")
    return ReadPropRows({ItemValue.attrib["name"]: TextValue})[0]
