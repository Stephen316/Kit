# SPDX-License-Identifier: MIT
"""Read both authored blind depths from one source-owned two-direction boss."""

from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import error as StructError, unpack_from

from OperationFields import ReadBytes, Require


def Depth(record, data, slot, stream):
    from BossDirectionState import LocalDimension
    from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName

    display = record.FieldsValue[slot]
    dimension, parameter, identity = LocalDimension(display)
    Require(record.StartOffset < display.StartOffset < dimension.StartOffset < parameter.StartOffset
            < parameter.EndOffset <= dimension.EndOffset <= display.EndOffset <= record.EndOffset
            and dimension.FieldsValue.get("f68") == 0 and parameter.FieldsValue.get("f68") == 0,
            "two-direction depth does not own its live local parameter")
    value = RequireScalar(parameter.FieldsValue.get("f58"))
    offset = parameter.EndOffset - 9
    Require(parameter.StartOffset < offset and data[offset + 8] == 0
            and unpack_from("<d", data, offset)[0] == value and value > 0 and isfinite(value * 1000),
            "invalid owned two-direction depth scalar")
    return dict(metres=value, millimetres=value * 1000, dimension_id=identity,
                parameter_name=ReadNativeName(parameter), provenance=dict(stream=stream,
                    owner_slot=f"f818.{slot}", display_offset=display.StartOffset, display_end=display.EndOffset,
                    parameter_class="moLengthParameter_c", parameter_offset=parameter.StartOffset,
                    parameter_end=parameter.EndOffset, field="f58", offset=offset, length=8, encoding="f64le"))


def Bind(data, operation, feature, record, stream):
    from BossDirectionState import ReadDirections
    from InferenceGrid.Authoring.Mirror.Decode import Items, Node

    state = ReadDirections(data, operation, feature, record.StartOffset, record.EndOffset, record)
    fields = Node(record, "moEndSpec_c")
    Require(state["both_directions"] and state["first_end_condition"] == state["second_end_condition"] == 0
            and all(fields[key] is None for key in ("f138", "f90", "fc8", "fd0"))
            and all(fields[key] == 0 for key in ("fa0", "fb8", "fbc", "fc0", "fc4", "fb0", "fb4", "f12c", "f130"))
            and all(not Items(fields[key]) for key in ("f28", "f48", "fe0", "f100"))
            and Node(fields["f140"], "moFromEndSpec_c")["t"] == 0,
            "only ordinary blind ends from the sketch plane are supported")
    first, second = (Depth(record, data, slot, stream) for slot in ("f18", "f20"))
    Require(first["provenance"]["display_end"] <= second["provenance"]["display_offset"],
            "two-direction depth display spans overlap")
    return dict(owner_id=feature.object_id, owner_name=feature.name, profile_id=operation.profile_id,
                direction=state, first=first, second=second)


def Extract(raw, owner_id):
    """Return both directed depth values and exact byte provenance from the source."""
    from BossMergeResult import FindSpec
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative
    from UpToPlaneEnd import GENERATION, STREAM

    Require(type(owner_id) is int and owner_id > 0, "invalid two-direction owner id")
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported SOLIDWORKS archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    operations = [op for op in model.operations if op.object_id == owner_id]
    features = [f for f in model.features if f.object_id == owner_id and f.class_name == "moExtrusion_c"]
    Require(model.active_configuration_id == 0 and len(operations) == len(features) == 1,
            "no unique two-direction boss owner in active Config-0")
    operation, feature = operations[0], features[0]
    Require(operation.kind == "join" and (operation.family_code, operation.operation_code) == (320, 0)
            and operation.schema_code in (64, 192) and operation.profile_id in operation.dependencies
            and feature.native_stream == operation.native_stream == STREAM
            and type(feature.native_offset) is int and type(feature.native_end) is int
            and 0 < feature.native_offset < feature.native_end <= len(data), "outside two-direction boss scope")
    record = FindSpec(archive, data, feature)
    return Bind(data, operation, feature, record, STREAM)


def Project(path, source_sha256, owner_id):
    """Return source-pinned provisional two-direction depth observations."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id, publication=False,
                  native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working two-direction source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working two-direction source changed during decode")
        return dict(result, status="provisional", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as error:
        return dict(result, reason=str(error)[:240])
