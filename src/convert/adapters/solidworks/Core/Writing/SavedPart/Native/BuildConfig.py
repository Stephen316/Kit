from copy import deepcopy as DeepCopy
from uuid import UUID

from convert.adapters.solidworks.Archive.Config.ConfigGraph import ConfigGraph
from convert.adapters.solidworks.Archive.Config.Members.CheckBlockOwner import (
    CheckBlockOwner,
)
from convert.adapters.solidworks.Archive.Config.WriteConfigMut import WriteConfigMut
from convert.adapters.solidworks.Archive.Header.HeaderFields import KHeaderVersion
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.ReadSavedDepth import (
    CheckComplete,
)

# the saved configuration admits exactly these three typed fixed width owners
KConfigFields = tuple(
    {
        "schema": SchemaName,
        "field": FieldName,
        "object_class": OwnerName,
        "length_rule": "fixed_native_field",
        "declared_length": 16,
        "observed_length": 16,
        "completed": True,
    }
    for SchemaName, FieldName, OwnerName in (
        ("moModel_c.FUN_4c22ec80", "f784", "moPart_c"),
        ("moModel_c.FUN_4c22ec80", "f7a4", "moPart_c"),
        ("moSketchBlockMgr_c", "f380", "moSketchBlockMgr_c"),
    )
)

# model initializers are independently known to be nil for the supported saved path
KNilFields = ("f784", "f7a4")


# a private model allocation lets the writer reconstruct fixed fields without mutating its input
def BuildConfig(
    SourceValue: ConfigGraph, HeaderValue: ArchiveNode
) -> tuple[bytes, ConfigGraph]:
    CheckComplete(SourceValue.ReportValue)
    if SourceValue.ReportValue["native_byte_fields"] != KConfigFields:
        raise ValueError("the saved configuration uses an unclassified fixed field")
    RootValue = DeepCopy(SourceValue.RootValue)
    Fields = RootValue.FieldsValue
    if any(Fields[FieldName] != bytes(16) for FieldName in KNilFields):
        raise ValueError("a saved model initializer is outside the proven nil state")
    BlockValue = ArchiveNode.RequireNode(Fields["fe80"])
    if BlockValue.ClassValue != RuntimeClass("moSketchBlockMgr_c", 1):
        raise ValueError("the saved sketch-block identity lacks its actual manager")
    CheckBlockOwner(BlockValue)
    IdentityBytes = BlockValue.FieldsValue["f380"]
    if not isinstance(IdentityBytes, bytes):
        raise ValueError("the saved sketch-block manager has no typed identity")
    Identity = UUID(bytes_le=IdentityBytes)
    if Identity.version != 4 or Identity.bytes_le != IdentityBytes:
        raise ValueError(
            "the saved sketch-block identity is outside the Windows UUID4 state"
        )
    for FieldName in KNilFields:
        Fields[FieldName] = bytes(16)
    BlockValue.FieldsValue["f380"] = Identity.bytes_le
    Output, Allocation = WriteConfigMut(RootValue, KHeaderVersion, HeaderValue)
    if Allocation.ReportValue["native_byte_fields"] != KConfigFields:
        raise ValueError("the saved configuration emitted an unclassified fixed field")
    return Output, Allocation
