from re import fullmatch as MatchName

from convert.adapters.solidworks.Archive.Config.ReadPartConfig import ReadPartConfig
from convert.adapters.solidworks.Archive.Header.HeaderFields import KHeaderVersion
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Properties.ReadCustomProps import ReadCustomProps
from convert.adapters.solidworks.Core.Properties.ReadPropId import ReadPropId
from convert.adapters.solidworks.Core.Properties.ReadPropOwners import (
    CheckPropConfig,
    ReadPropOwners,
)
from interchange.document.Models.DocumentModel import CadDocument


# each configuration stream retains its own native id without ordinal or active configuration fallback
def ReadConfigProps(
    Document: CadDocument, Archive: SldprtArchive, VersionValue: int
) -> dict[int, dict[str, str]]:
    ResultValue: dict[int, dict[str, str]] = {}
    NamesValue = tuple(
        NameValue
        for NameValue in Archive.streams
        if NameValue.startswith("docProps/Config-")
    )
    if not NamesValue:
        return ResultValue
    OwnersValue = ReadPropOwners(Document, Archive, VersionValue)
    for NameValue in NamesValue:
        MatchValue = MatchName(
            r"docProps/Config-(0|[1-9][0-9]*)-Properties\.xml", NameValue
        )
        if MatchValue is None:
            raise ValueError(
                "part configuration property stream has an unsupported name"
            )
        IdentValue = ReadPropId(MatchValue.group(1))
        if IdentValue not in OwnersValue or IdentValue in ResultValue:
            raise ValueError(
                "part configuration property stream has a stale or duplicate owner"
            )
        ResultValue[IdentValue] = ReadCustomProps(Archive.require(NameValue), True)
    return ResultValue


# a present qualified empty sidecar has an owner even when the overall write scope refuses
def ReadConfigEmpty(
    Document: CadDocument, Archive: SldprtArchive
) -> dict[str, int | str] | None:
    try:
        FieldsValue = ReadConfigProps(Document, Archive, KHeaderVersion)
        if len(FieldsValue) != 1:
            return None
        OwnerId, Values = next(iter(FieldsValue.items()))
        if Values:
            return None
        CheckPropConfig(Document, ReadPartConfig(Archive))
    except (TypeError, ValueError, KeyError, SyntaxError):
        return None
    ConfigValue = Document.configurations[0]
    return {
        "configuration_id": ConfigValue.id,
        "native_configuration_id": OwnerId,
        "name": ConfigValue.name,
    }
