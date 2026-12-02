from collections.abc import MutableMapping
from dataclasses import dataclass as DataClass
from struct import pack as PackValue
from typing import cast as CastValue

from convert.adapters.solidworks.Archive.Config.ConfigGraph import ConfigGraph
from convert.adapters.solidworks.Archive.Header.HeaderFields import KHeaderVersion
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
from convert.adapters.solidworks.Archive.Resolved.WriteResolMut import WriteResolMut
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.ConfigAliases import (
    ConfigAliases,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Native.ReadSavedDepth import (
    ReadSavedDepth,
)

# the sole proved packed resolved field belongs to the driving distance display
KDistanceClass = RuntimeClass("moDisplayDistanceDim_c", 1)


# resolved cloning retains existing aliases while allocating newly emitted nodes once
@DataClass(frozen=True, slots=True)
class ResolvedClone:
    Aliases: dict[int, ArchiveNode]
    KnownValues: frozenset[int]
    DistanceData: bytes

    # early alias registration preserves cycles without emitting a duplicate node
    def CloneNode(self, NodeValue: ArchiveNode) -> ArchiveNode:
        KeyValue = id(NodeValue)
        if KeyValue in self.Aliases:
            return self.Aliases[KeyValue]
        if (
            KeyValue not in self.KnownValues
            or type(NodeValue.ClassValue) is not RuntimeClass
        ):
            raise ValueError("resolved feature references a node outside its typed map")
        Result = ArchiveNode(NodeValue.ClassValue, {})
        self.Aliases[KeyValue] = Result
        for FieldName, FieldValue in NodeValue.FieldsValue.items():
            Result.FieldsValue[FieldName] = CloneField(
                self, NodeValue, FieldName, FieldValue
            )
        return Result

    # known field grammars contain references and scalars with one explicit packed exception
    def CloneValue(self, ValueData: object) -> object:
        if isinstance(ValueData, ArchiveNode):
            return self.CloneNode(ValueData)
        if isinstance(ValueData, dict):
            Fields = CastValue(dict[str, object], ValueData)
            return {
                FieldName: self.CloneValue(FieldValue)
                for FieldName, FieldValue in Fields.items()
            }
        if isinstance(ValueData, tuple):
            return tuple(
                self.CloneValue(FieldValue)
                for FieldValue in CastValue(tuple[object, ...], ValueData)
            )
        if isinstance(ValueData, list):
            return [
                self.CloneValue(FieldValue)
                for FieldValue in CastValue(list[object], ValueData)
            ]
        if type(ValueData) in (int, float, str, bool, type(None)):
            return ValueData
        raise ValueError(
            "saved resolved data has an opaque or unclassified typed value"
        )


# raw archive fields require a typed semantic replacement before changing allocation
def CloneField(
    OwnerGraph: ResolvedClone,
    OwnerValue: ArchiveNode,
    FieldName: str,
    ValueData: object,
) -> object:
    if OwnerValue.ClassValue != KDistanceClass or FieldName != "f5b0":
        return OwnerGraph.CloneValue(ValueData)
    Display = NativeRecord(ValueData)
    HeaderFields = ("elem", "alloc_a", "alloc_b", "n")
    if (
        set(Display) != {*HeaderFields, "data"}
        or Display["data"] != OwnerGraph.DistanceData
    ):
        raise ValueError("the saved displayed distance differs from its driving depth")
    return {
        **{
            FieldName: OwnerGraph.CloneValue(Display[FieldName])
            for FieldName in HeaderFields
        },
        "data": OwnerGraph.DistanceData,
    }


# link order and the packed driving value must be known before allocating the saved stream
def BuildResolved(LinkValue: NativeLink, ConfigValue: ConfigGraph) -> bytes:
    Resolved = LinkValue.ResolvedValue
    DepthValue = ReadSavedDepth(LinkValue)
    Expected = (
        {
            "schema": "dm.FUN_4bd03960",
            "field": "data",
            "object_class": KDistanceClass.NameValue,
            "length_rule": "count_times_native_binary64_width",
            "element_type": "f64",
            "element_count": 1,
            "typed_values": (DepthValue,),
            "declared_length": 8,
            "observed_length": 8,
            "completed": True,
        },
    )
    if Resolved.ReportValue["native_byte_fields"] != Expected:
        raise ValueError("saved resolved data has an unclassified packed field")
    OwnerValue = ResolvedClone(
        ConfigAliases(LinkValue.ConfigValue, ConfigValue),
        frozenset(id(Entry.EntryValue) for Entry in Resolved.MapValue.EntriesValue),
        PackValue("<d", DepthValue),
    )
    RootsValue = tuple(
        OwnerValue.CloneNode(RootValue) if RootValue is not None else None
        for RootValue in Resolved.RootsValue
    )
    ExtraValue = CastValue(
        MutableMapping[str, object] | None, OwnerValue.CloneValue(Resolved.ExtraFields)
    )
    return WriteResolMut(
        RootsValue,
        ExtraValue,
        KHeaderVersion,
        ConfigValue.MapValue,
        Resolved.ContextValue,
        WriteSource=True,
    )[0]
