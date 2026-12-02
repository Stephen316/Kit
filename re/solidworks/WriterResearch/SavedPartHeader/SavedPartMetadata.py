"""Generate the admitted saved document and package metadata from typed owners."""

from dataclasses import dataclass

from PartDocProperties import (
    CoreProperties, CustomSummary, EncodeConfigurationProperties, EncodeDocumentProperties, ReadCoreProperties,
)
from PartEModelLicense import EncodeEModelLicense, KEModelLicense
from PartOle import EncodePartOle, OleInventory, ReadPartOle
from PartOpc import CORE_PROPERTIES, CUSTOM_PROPERTIES_XML, EncodePartOpc
from PartOpenTime import EncodePartOpenTime, OPEN_TIME_STREAM, PartOpenTime, ReadPartOpenTime
from PartProperties import CUSTOM_PROPERTIES, EncodePartProperties, PartPropertyInventory, ReadPartProperties
from PartSectionProperties import KConfigXml
from convert.adapters.solidworks.Archive.Header.HeaderFields import KHeaderVersion
from convert.adapters.solidworks.Container.Bookkeeping import EncodePartMeta, PartStamps
from convert.adapters.solidworks.Core.Properties.ReadCustomProps import ReadCustomProps


@dataclass(frozen=True)
class SavedMetadata:
    properties: PartPropertyInventory
    core: CoreProperties
    opened: PartOpenTime
    ole: OleInventory
    package: int
    stamps: PartStamps


def capture_saved_metadata(archive, header):
    version = KHeaderVersion
    fields = header.FieldsValue
    properties = ReadPartProperties(version, archive.require(CUSTOM_PROPERTIES))
    if ReadCustomProps(archive.require(CUSTOM_PROPERTIES_XML), False) or ReadCustomProps(archive.require(KConfigXml), True):
        raise ValueError("the saved basic line Boss only owns an empty property manager")
    return SavedMetadata(
        properties, ReadCoreProperties(version, archive.require(CORE_PROPERTIES)),
        ReadPartOpenTime(version, archive.require(OPEN_TIME_STREAM)),
        ReadPartOle(version, archive.streams), fields["f7c"],
        PartStamps(fields["f70"], fields["f40"], fields["f44"]),
    )


def emit_saved_metadata(state):
    version = KHeaderVersion
    members = EncodeDocumentProperties(version, state.core, CustomSummary(False, 0))
    members.update(EncodeConfigurationProperties(version, 0, 0))
    members.update(EncodePartOpc(version, members))
    members.update(EncodePartOle(version, state.ole))
    members.update(EncodePartMeta(version, state.stamps))
    members[CUSTOM_PROPERTIES] = EncodePartProperties(version, state.properties)
    members[OPEN_TIME_STREAM] = EncodePartOpenTime(version, state.opened)
    members[KEModelLicense] = EncodeEModelLicense(version, state.package)
    return members
