from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
from convert.adapters.solidworks.Archive.Cmgr.WriteCmgrMut import WriteCmgrMut
from convert.adapters.solidworks.Archive.CmgrHeader.ReadMgrHeader import ReadMgrHeader
from convert.adapters.solidworks.Archive.CmgrHeader.WriteMgrHeader import WriteMgrHeader
from convert.adapters.solidworks.Archive.Definition.ReadModelDef import ReadModelDef
from convert.adapters.solidworks.Archive.Definition.WriteModelDef import WriteModelDef
from convert.adapters.solidworks.Archive.Header.HeaderFields import KHeaderVersion
from convert.adapters.solidworks.Archive.History.ReadHistGraph import ReadHistGraph
from convert.adapters.solidworks.Archive.History.WriteHistGraph import WriteHistGraph
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.BuildConfig import (
    BuildConfig,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.BuildHeaders import (
    BuildHeaders,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.BuildResolved import (
    BuildResolved,
)

# history and biography use the same archive grammar while retaining distinct journals
KHistoryNames = ("_MO_VERSION_19000/History", "_MO_VERSION_19000/Biography")


# typed manager and document stores own their actual standalone objects during reconstruction
def BuildStores(Archive: SldprtArchive) -> dict[str, bytes]:
    ManagerName = "Contents/CMgr"
    DirectoryName = "Contents/CMgrHdr2"
    DefinitionName = "Contents/Definition"
    Manager = ReadCmgrMut(Archive.require(ManagerName), KHeaderVersion)
    if Manager.RootValue.FieldsValue["f658"] != 1:
        raise ValueError("saved store reconstruction requires the actual saved manager")
    Directory = ReadMgrHeader(Archive.require(DirectoryName), KHeaderVersion)
    Definition = ReadModelDef(Archive.require(DefinitionName), KHeaderVersion)
    Members = {
        ManagerName: WriteCmgrMut(Manager.RootValue, KHeaderVersion),
        DirectoryName: WriteMgrHeader(Directory.RootValue, KHeaderVersion)[0],
        DefinitionName: WriteModelDef(Definition.GraphValue).OutputValue,
    }
    for StoreName in KHistoryNames:
        OwnerValue = ReadHistGraph(Archive.require(StoreName), KHeaderVersion).RootValue
        Members[StoreName] = WriteHistGraph(OwnerValue, KHeaderVersion)[0]
    return Members


# the binary lane owns only typed members and shares the new allocation with resolved features
def BuildNative(Archive: SldprtArchive, LinkValue: NativeLink) -> dict[str, bytes]:
    HeaderValue, Headers = BuildHeaders(Archive, LinkValue)
    ConfigData, ConfigValue = BuildConfig(LinkValue.ConfigValue, HeaderValue)
    Members = {
        LinkValue.ConfigName: ConfigData,
        LinkValue.StreamName: BuildResolved(LinkValue, ConfigValue),
        **BuildStores(Archive),
    }
    if any(
        Archive.require(MemberName) != MemberData
        for MemberName, MemberData in Members.items()
    ):
        raise ValueError(
            "unchanged saved binary members disagree with preservation readback"
        )
    return {**Headers, **Members}


# the package needs a stable binary member builder alongside independent sidecar builders
BuildSavedNative = BuildNative
