from convert.adapters.solidworks.Archive.Config.ConfigGraph import ConfigGraph
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.ReadSavedDepth import (
    CheckComplete,
)


# the same slot number is useful only when its typed identity still denotes the same owner
def CheckAliasNode(Before: ArchiveNode, After: object) -> ArchiveNode:
    NamesValue = (
        ("f140", "f12c", "f130", "body_kind")
        if Before.ClassValue == RuntimeClass("moAtom_c", 1)
        else ()
    )
    if type(Before.FieldsValue.get("f08")) is int:
        NamesValue = (*NamesValue, "f08")
    if (
        not isinstance(After, ArchiveNode)
        or Before.ClassValue != After.ClassValue
        or any(
            Before.FieldsValue.get(FieldName) != After.FieldsValue.get(FieldName)
            for FieldName in NamesValue
        )
    ):
        raise ValueError(
            "generated configuration node identity differs from the saved model"
        )
    return After


# resolved references must reach the newly allocated configuration prefix before emission
def ConfigAliases(
    SourceValue: ConfigGraph, TargetValue: ConfigGraph
) -> dict[int, ArchiveNode]:
    CheckComplete(TargetValue.ReportValue)
    if (
        SourceValue.VersionValue != TargetValue.VersionValue
        or SourceValue.MapValue.CounterValue != TargetValue.MapValue.CounterValue
    ):
        raise ValueError(
            "saved resolved generation requires the exact linked configuration prefix"
        )
    Before = {
        Entry.IndexValue: Entry.EntryValue
        for Entry in SourceValue.MapValue.EntriesValue
    }
    After = {
        Entry.IndexValue: Entry.EntryValue
        for Entry in TargetValue.MapValue.EntriesValue
    }
    if Before.keys() != After.keys():
        raise ValueError(
            "generated configuration slot roster differs from the saved model"
        )
    Owners: dict[int, ArchiveNode] = {}
    for SlotValue, NodeValue in Before.items():
        OtherValue = After[SlotValue]
        if isinstance(NodeValue, ArchiveNode):
            Owners[id(NodeValue)] = CheckAliasNode(NodeValue, OtherValue)
        elif NodeValue != OtherValue:
            raise ValueError(
                "generated configuration descriptor differs from the saved model"
            )
    if Owners.get(id(SourceValue.RootValue)) is not TargetValue.RootValue:
        raise ValueError(
            "generated resolved stream would alias a foreign configuration root"
        )
    return Owners
