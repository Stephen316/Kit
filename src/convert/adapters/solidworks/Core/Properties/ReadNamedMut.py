from xml.etree.ElementTree import Element

from convert.adapters.solidworks.Core.Properties.ReadLiteralProp import ReadLiteralProp


# named section values need a shared admission path before their dictionary is checked
def ReadNamedMut(
    ItemValue: Element,
    IdentValue: int,
    IsConfig: bool,
    IsUser: bool,
    AuthoredValues: dict[str, str],
    ExpectedNames: dict[str, int],
    SeenNames: set[str],
) -> None:
    if not IsUser or IdentValue < 3 or len(AuthoredValues) >= 4096:
        raise ValueError("part property has an unsupported named owner")
    NameValue, TextValue = ReadLiteralProp(ItemValue, IsConfig)
    FoldedName = NameValue.casefold()
    if FoldedName in SeenNames:
        raise ValueError("part property section repeats a value name")
    SeenNames.add(FoldedName)
    AuthoredValues[NameValue] = TextValue
    ExpectedNames[NameValue] = IdentValue
