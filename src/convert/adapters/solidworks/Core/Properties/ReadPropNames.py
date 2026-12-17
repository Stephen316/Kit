from xml.etree.ElementTree import Element

from convert.adapters.solidworks.Core.Properties.ReadPropId import ReadPropId


# dictionary names must be unique without relying on their original letter case
def ReadPropNames(SectionValue: Element) -> dict[str, int]:
    ResultValue: dict[str, int] = {}
    SeenNames: set[str] = set()
    for ItemValue in SectionValue:
        if ItemValue.tag != "propertyNameDictionaryElement":
            continue
        HasBadShape = set(ItemValue.attrib) != {"name", "pid"} or len(ItemValue) != 0
        if HasBadShape or (ItemValue.text or "").strip():
            raise ValueError("part property dictionary has unclassified structure")
        NameValue = ItemValue.attrib["name"]
        FoldedName = NameValue.casefold()
        if FoldedName in SeenNames:
            raise ValueError("part property dictionary repeats a name")
        SeenNames.add(FoldedName)
        ResultValue[NameValue] = ReadPropId(ItemValue.get("pid"))
    return ResultValue
