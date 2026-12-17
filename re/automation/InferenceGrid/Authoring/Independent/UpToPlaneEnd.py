# SPDX-License-Identifier: MIT
"""Read a bounded local plane reference from a SOLIDWORKS boss end specification."""
from functools import partial
from hashlib import sha256
from math import isclose
from pathlib import Path
from struct import error as StructError, unpack_from

from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Archive.Bodies.NormalizeCount import NormalizeCount
from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
from convert.adapters.solidworks.Archive.Cmgr.ReadCmgrMut import ReadCmgrMut
from convert.adapters.solidworks.Archive.Config.MakeLinkContext import MakeLinkContext
from convert.adapters.solidworks.Archive.Config.ReadConfigMut import ReadConfigMut
from convert.adapters.solidworks.Archive.Counts.ReadCount import ReadCount
from convert.adapters.solidworks.Archive.Header.ReadNativeHeader import ReadHeaderGraph
from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
from convert.adapters.solidworks.Archive.Maps.MapSnapshot import MapSnapshot
from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
from convert.adapters.solidworks.Archive.Resolved.FindModelRoot import FindModelRoot
from convert.adapters.solidworks.Archive.Resolved.MakeResolvedCtx import MakeResolvedCtx
from convert.adapters.solidworks.Container.Archive import ContainerMo, KClassRefKind, ReadTag
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
from convert.adapters.solidworks.Core.Native import DecodeNative, EndSpec, ParseClasses
from InferenceGrid.Authoring.Mirror.Decode import Items, Node, Vector
from InferenceGrid.Authoring.Mirror.Grammar import Extend
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require

CONFIG = "Contents/Config-0"
STREAM = CONFIG + "-ResolvedFeatures"
GENERATION = 19000


def OpenTypedPrefix(archive, data, stop):
    header = ReadHeaderGraph(archive.require(CONFIG + "-ModelHeader"), GENERATION)
    config = ReadConfigMut(archive.require(CONFIG), GENERATION, header)
    manager = ReadCmgrMut(archive.require("Contents/CMgr"), GENERATION)
    rules = Extend(MakeResolvedCtx(GENERATION, config.MapValue, MakeLinkContext(config, manager),
                                   None, ReadSource=True))
    body = partial(ReadBodyMut, rules)
    base, = unpack_from("<I", data)
    Require(base == config.MapValue.CounterValue, "resolved map differs from its configuration")
    count, cursor = ReadCount(data, 4, LimitValue=stop)
    reader = GraphReader(BinaryReader(data, cursor, stop), ArchiveMaps(base, config.MapValue), body)
    return reader, NormalizeCount(count, ""), FindModelRoot(config.MapValue)


def EndNode(archive, data, stop, start, end):
    reader, count, part = OpenTypedPrefix(archive, data, stop)
    tag = ReadTag(data, start)
    Require(tag.kind == KClassRefKind and tag.size == 2, "unsupported end specification tag")
    for _ in range(count):
        Require(reader.Cursor.GetRemaining() > 0, "end specification class is absent from the typed prefix")
        ReadNodeMut(reader)
        slot = reader.MapValue.EntryMap.get(tag.index)
        if slot is not None:
            Require(getattr(slot.EntryValue, "NameValue", None) == "moEndSpec_c"
                    and slot.EntryValue.SchemaValue == 1, "end specification tag names a different class")
            break
    else:
        raise ValueError("end specification class is absent from the typed prefix")
    # This window contains no prior allocations from the skipped records. Allocate beyond
    # the maximum possible archive slot count to avoid resolving such links locally.
    isolated_base = reader.MapValue.BaseValue + len(data) + 1
    snapshot = MapSnapshot(isolated_base, reader.MapValue.Snapshot().EntriesValue)
    local = GraphReader(BinaryReader(data, start, end), ArchiveMaps(isolated_base, snapshot), reader.BodyReader)
    specification = ReadNodeMut(local)
    Require(specification is not None and specification.StartOffset == start
            and specification.EndOffset <= end, "end specification escaped its feature")
    return specification, part


def Extract(raw, owner_id):
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported SOLIDWORKS archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    operation, = [op for op in model.operations if op.object_id == owner_id]
    feature, = [item for item in model.features if item.object_id == owner_id]
    Require(operation.kind == "join" and operation.family_code == 320 and operation.operation_code == 0
            and operation.schema_code in (64, 192) and operation.termination_code == 4
            and operation.direction_code == 0 and operation.length_mm is None and not operation.depth_copies
            and not feature.dimensions and feature.native_stream == operation.native_stream == STREAM,
            "outside local up-to-plane boss scope")
    start, stop = feature.native_offset, feature.native_end
    Require(type(start) is int and type(stop) is int and 0 < start < stop <= len(data),
            "invalid extrusion owner range")
    root, = [cls for cls in ParseClasses(data) if cls.name == "moICE_c"
             and cls.offset + 6 + len(cls.name) == start]
    end = EndSpec(data, start, stop)
    Require(end is not None and (end.termination_code, end.direction_code, end.second_direction_code) == (4, 0, 0),
            "end specification disagrees with feature termination")
    specification, part = EndNode(archive, data, root.offset, end.offset, stop)
    fields = Node(specification, "moEndSpec_c")
    Require(tuple(fields[k] for k in ("f0c", "f10", "f08", "f88", "f8c", "f128")) == (4, 0, 1, 0, 0, 1)
            and all(fields[k] is None for k in ("f138", "f90", "f18", "f20", "fc8", "fd0"))
            and all(fields[k] == 0 for k in ("fb8", "fbc", "fc0", "fc4", "fb0", "fb4", "f12c", "f130"))
            and Node(fields["f140"], "moFromEndSpec_c")["t"] == 0
            and fields["has_f28"] == fields["has_f48"] == 1
            and all(not Items(fields[k]) for k in ("f48", "fe0", "f100")),
            "unsupported direction, display, start, or reference state")
    reference, = Items(fields["f28"])
    wrap = Node(reference, "moPlaneRef_w")
    component = wrap["f58"]
    link = Node(component, "moCompRefPlane_c")
    unit = Node(link["f58"], "moUnitComponent_c")
    Require(specification.StartOffset < reference.StartOffset < component.StartOffset
            < component.EndOffset <= reference.EndOffset <= specification.EndOffset
            and link["ff8"] is None and unit["owner"] is part and not unit["has_ext"]
            and wrap["f60"] is None and not wrap["has_f10"] and not wrap["has_f18"],
            "external or transformed plane reference")
    target_id = link["ff0"]["f00"]
    Require(type(target_id) is int and target_id > 0, "missing local datum identity")
    target, = [item for item in model.features if item.object_id == target_id]
    plane, = [item for item in model.planes if item.object_id == target_id]
    point, normal = Vector(wrap["fd0"]), Vector(wrap["fe8"])
    Require(not plane.principal and target.kind == "Plane"
            and 0 < target.native_offset <= plane.native_offset < target.native_end <= start
            and plane.native_length is not None and plane.native_offset + plane.native_length <= root.offset
            and all(isclose(p * 1000, v, abs_tol=1e-8, rel_tol=1e-12)
                    for p, v in zip(point, plane.origin_mm, strict=True))
            and all(isclose(p, v, abs_tol=1e-12) for p, v in zip(normal, plane.normal, strict=True)),
            "typed reference and local datum geometry disagree")
    return dict(owner_id=owner_id, owner_name=feature.name, target_id=target_id, target_name=target.name,
                end_condition=4, depth_m=None, point_m=point, normal=normal, stream=STREAM,
                specification_offset=end.offset, reference_offset=reference.StartOffset,
                reference_end=reference.EndOffset, target_offset=target.native_offset)


def Project(path, source_sha256, owner_id):
    """Return a provisional end reference for one exact owner in an arbitrary input."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  registry_admission=False, native_acceptance="not_established")
    try:
        path = Path(path).absolute()
        raw = ReadBytes(path)
        Require(type(owner_id) is int and owner_id > 0 and sha256(raw).hexdigest() == source_sha256,
                "working extrusion owner or source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(path) == raw, "working extrusion source changed")
        return dict(result, status="provisional_reference", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as exc:
        return dict(result, reason=str(exc)[:240])
