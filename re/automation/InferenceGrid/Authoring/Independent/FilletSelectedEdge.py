# SPDX-License-Identifier: MIT
"""Resolve the selected vertical edge of one source-owned constant fillet."""

from hashlib import sha256
from math import hypot, isclose
from pathlib import Path
from struct import error as StructError

from OperationFields import ReadBytes, Require


def Cursor(data, start, stop, maps):
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor

    classes = {index: item.EntryValue.NameValue for index, item in maps.EntryMap.items()
               if isinstance(item.EntryValue, RuntimeClass)}
    objects = {index: item.EntryValue.ClassValue.NameValue for index, item in maps.EntryMap.items()
               if isinstance(item.EntryValue, ArchiveNode)}
    value = ArchiveCursor(data[:stop], start, maps.CounterValue, classes, objects)
    value.PointerEvents = []
    return value


def BindTransitions(cursor, maps, data):
    from convert.adapters.solidworks.Archive.Maps.AddEntryMut import AddEntryMut
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, ReadTag

    for offset, counter, kind, name, index in cursor.PointerEvents:
        Require(counter == maps.CounterValue, "fillet selector archive map counter differs")
        if kind == KDefinitionKind:
            schema = ReadTag(data, offset).schema
            Require(schema == 1 and AddEntryMut(maps, RuntimeClass(name, schema)) == counter,
                    "fillet selector class allocation differs")
        if kind in (KDefinitionKind, KClassRefKind):
            slot = ArchiveNode(RuntimeClass(name, 1), {}, offset, None)
            slot.IndexValue = AddEntryMut(maps, slot)
            Require(slot.IndexValue == index, "fillet selector object allocation differs")
    Require(cursor.NextIndex == maps.CounterValue, "fillet selector map end differs")


def EdgeReference(cursor, kind):
    from convert.adapters.solidworks.Resolved.FaceIdentity import KCapClass, KEdgeClass, ReadSurfaceId, SurfaceKey

    start = cursor.Offset
    _, _, reference = cursor.TakePointer(("moEdgeRef_c",), kind, CompactOnly=True)
    Require(cursor.ReadInts("<3Ii") == (1, 0, 4, 512), "fillet edge does not carry exactly four incident surfaces")
    cursor.ReadInts("<I")
    cursor.ReadPoint(2)
    cursor.ReadNull()
    sides = [ReadSurfaceId(cursor, KEdgeClass) for _ in range(2)]
    caps = [ReadSurfaceId(cursor, KCapClass, IsCap=True) for _ in range(2)]
    Require(cursor.ReadInts("<5iH") == (0, 0, 19000, 0, 0, 0)
            and len({SurfaceKey(surface)[:3] for surface in sides + caps}) == 1
            and len({side["occurrence"] for side in sides}) == 2
            and {cap["occurrence"] for cap in caps} == {0, 1},
            "fillet edge surfaces do not identify two seed sides and both local caps")
    return dict(object_index=reference, offset=start, end=cursor.Offset, side_surfaces=sides, cap_surfaces=caps)


def ComponentEdge(cursor, kind, history, *, inline_allowed=False):
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KObjectRefKind, ReadTag
    from convert.adapters.solidworks.Container.LocalFrame import ReadLocalPart
    from convert.adapters.solidworks.Resolved.FaceIdentity import SurfaceKey

    start = cursor.Offset
    _, _, component = cursor.TakePointer(("moCompEdge_c",), kind, CompactOnly=True)
    _, part = ReadLocalPart(cursor, 19000)
    Require(cursor.ReadInts("<B") == (0,), "transformed fillet edge is outside the local scope")
    reference_offset = cursor.Offset
    inline = ReadTag(cursor.BlobValue, reference_offset).kind == KClassRefKind
    if inline:
        Require(inline_allowed, "unexpected separately materialized radius edge reference")
        selected = EdgeReference(cursor, KClassRefKind)
        Require(all([SurfaceKey(row) for row in selected[name]] == [SurfaceKey(row) for row in history[name]]
                    for name in ("side_surfaces", "cap_surfaces")), "selected inline edge differs from the history edge")
        reference = selected["object_index"]
    else:
        _, _, reference = cursor.TakePointer(("moEdgeRef_c",), KObjectRefKind, CompactOnly=True)
        Require(reference == history["object_index"], "component does not alias the expected local edge")
        selected = history
    cursor.ReadNull()
    Require(cursor.ReadInts("<i") == (0,) and cursor.ReadPoint(3) == cursor.ReadPoint(3) == (0.0, 0.0, 0.0)
            and cursor.ReadInts("<H" if inline else "<4H") == (0,) * (1 if inline else 4),
            "alternate fillet edge component tail")
    return dict(object_index=component, local_part=part, reference_object=reference,
                reference_offset=reference_offset, reference_record_offset=selected.get("offset"),
                reference_record_end=selected.get("end"), inline_reference=inline, offset=start, end=cursor.Offset)


def ReadSelector(data, node, prefix, radius):
    from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
    from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, KObjectRefKind
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId

    maps = prefix.MapValue
    cursor = Cursor(data, node.EndOffset, radius["list_end"], maps)
    Require(cursor.ReadInts("<i") == (2,), "fillet source does not own the two observed history surface rows")
    owners = []
    for name in ("moSurfaceIdRep_c", "moFilletSurfIdRep_c"):
        cursor.TakePointer((name,), KDefinitionKind, CompactOnly=True)
        _, _, feature = cursor.TakePointer(("Fillet_c",), KObjectRefKind, CompactOnly=True)
        cursor.TakePointer(("moFR_c",), KClassRefKind, CompactOnly=True)
        _, _, file_owner = cursor.TakePointer(("moExtObject_c",), KObjectRefKind, CompactOnly=True)
        identity, clock = cursor.ReadInts("<iI")
        Require(feature == node.IndexValue and identity == NativeNodeId(node),
                "surface history does not alias the requested fillet")
        owners.append((file_owner, clock))
    Require(owners[0] == owners[1] and cursor.ReadInts("<iH") == (1, 1),
            "fillet result does not bind to one history edge")
    reference = EdgeReference(cursor, KDefinitionKind)
    Require(reference["side_surfaces"][0]["file_ref_object"] == owners[0][0],
            "fillet history edge belongs to a different file")
    selection_start = cursor.Offset
    cursor.TakePointer(("suObList",), KClassRefKind, CompactOnly=True)
    Require(cursor.ReadInts("<H") == (1,), "fillet has no unique selected component edge")
    selected = ComponentEdge(cursor, KDefinitionKind, reference, inline_allowed=True)
    for _ in range(3):
        cursor.TakePointer(("suObList",), KClassRefKind, CompactOnly=True)
        Require(cursor.ReadInts("<H") == (0,), "fillet has an additional selection list")
    Require(cursor.ReadInts("<6H") == (0,) * 6 and cursor.Offset == radius["list_offset"],
            "fillet selector does not reach the established radius list")
    cursor.TakePointer(("suObList",), KClassRefKind, CompactOnly=True)
    Require(cursor.ReadInts("<H") == (1,) and cursor.Offset == radius["wrapper_offset"],
            "selected edge does not have one matching radius item")
    cursor.TakePointer(("edgeRadiusObject_c",), KDefinitionKind, CompactOnly=True)
    radial = radius["owners"][0]
    Require(cursor.Offset == radial["offset"], "selected edge radius does not reach its live display")
    BindTransitions(cursor, maps, data)
    graph = GraphReader(BinaryReader(data, cursor.Offset, radius["list_end"]), maps, prefix.BodyReader)
    display = ReadNodeMut(graph)
    Require(display is not None and display.ClassValue.NameValue == radial["record_class"]
            and display.StartOffset == radial["offset"] and display.EndOffset == radial["end"],
            "real archive allocations disagree with the isolated radial owner")
    companion_cursor = Cursor(data, display.EndOffset, radius["list_end"], maps)
    companion = ComponentEdge(companion_cursor, KClassRefKind, dict(
        object_index=selected["reference_object"], offset=selected["reference_record_offset"],
        end=selected["reference_record_end"]))
    Require(companion_cursor.ReadInts("<i") == (0,) and companion_cursor.Offset == radius["list_end"]
            and companion["local_part"] == selected["local_part"]
            and companion["reference_object"] == selected["reference_object"],
            "radius component does not alias the same selected local edge")
    return dict(reference_object=selected["reference_object"], history_reference_object=reference["object_index"],
                reference_offset=selected["reference_record_offset"], reference_end=selected["reference_record_end"],
                history_reference_offset=reference["offset"], history_reference_end=reference["end"],
                selection_list_offset=selection_start, selected_component=selected, radius_component=companion,
                side_surfaces=reference["side_surfaces"], cap_surfaces=reference["cap_surfaces"])


def SeedSurfaceKey(node):
    from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative

    fields = NativeRecord(node.FieldsValue["f10"])
    reference = RequireNative(fields.get("f10"), "moFR_c")
    identity = NativeRecord(reference.FieldsValue["f10"])
    file = RequireNative(reference.FieldsValue["f08"], "moExtObject_c")
    return file.IndexValue, identity["f00"], identity["f08"], node.FieldsValue["f38"]


def SeedCorner(sketch, sides):
    from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
    from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
    from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows

    fields = sketch.FieldsValue
    points = NativeRows(fields["points"])
    lines = NativeRows(fields["lines"])
    Require(fields["nlines"] == len(lines) and fields["npoints"] == len(points)
            and not any(fields.get(name) for name in ("arcs", "ellipses", "parabolas", "splines", "parametric", "blocks")),
            "fillet seed is outside the ordinary rectangular profile scope")
    segments = {}
    for row in lines:
        line = NativeRecord(row["line"])
        if line["f54"] == 5 and line["f08"] == 0 and line["fd0"] == 0:
            continue
        member = line["f08"]
        Require(row["flags"] == 0 and type(member) is int and member > 0 and member not in segments
                and line["ext"] is None
                and tuple(line[key] for key in ("f54", "f38", "fd0", "fd4", "fe8")) == (4, 1, 1, 0, 0),
                "fillet seed does not own ordinary local profile lines")
        first = LineIndex(line, "fc8_s", "fc8", 65535)
        second = LineIndex(line, "fcc_s", "fcc", 65535)
        Require(first != second and min(first, second) >= 0 and max(first, second) < len(points),
                "fillet seed line endpoint escapes its sketch")
        segments[member] = frozenset((first, second))
    members = tuple(segments.values())
    slots = set().union(*members)
    Require(len(members) == len(set(members)) == len(slots) == 4
            and all(sum(slot in line for line in members) == 2 for slot in slots),
            "fillet seed does not own one closed four-sided profile")
    coordinates = {}
    for slot in slots:
        row = points[slot]
        point = NativeRecord(row["point"])
        Require(row["kind"] == 0 and point["ext"] is None, "profile corner belongs to an external point")
        values = NativeRecord(point["pos"])
        coordinates[slot] = tuple(RequireScalar(values[key]) for key in ("x", "y"))
    for slot in slots:
        adjacent = [coordinates[next(iter(line - {slot}))] for line in members if slot in line]
        x, y = coordinates[slot]
        (ax, ay), (bx, by) = [(u - x, v - y) for u, v in adjacent]
        scale = hypot(ax, ay) * hypot(bx, by)
        Require(scale > 0 and isclose((ax * bx + ay * by) / scale, 0.0, abs_tol=1e-10),
                "fillet seed corners are not right angles")
    first, second = [segments[row["occurrence"]] for row in sides]
    corner, = first & second
    return coordinates[corner], corner


def Endpoints(data, model, nodes, selector, stream):
    from BossDirectionState import ReadDirections
    from BossTwoDirectionDepth import Depth
    from InferenceGrid.Authoring.Mirror.Decode import Items, Node
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Container.Archive import ReadTag
    from convert.adapters.solidworks.Core.TypedResolved.Geometry.ReadPrismFrame import ReadPrismFrame
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.ReadParents import ReadParents
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
    from convert.adapters.solidworks.Resolved.FaceIdentity import SurfaceKey

    surfaces = selector["side_surfaces"] + selector["cap_surfaces"]
    seed_id = surfaces[0]["feature_id"]
    seed, = [node for node in nodes.values() if isinstance(node, ArchiveNode)
             and node.ClassValue.NameValue == "moExtrusion_c" and NativeNodeId(node) == seed_id]
    feature, = [f for f in model.features if f.object_id == seed_id and f.class_name == "moExtrusion_c"]
    operation, = [op for op in model.operations if op.object_id == seed_id]
    Require(operation.kind == "join" and (operation.family_code, operation.operation_code) == (320, 0)
            and (feature.native_stream, operation.native_stream) == (stream, stream)
            and seed.StartOffset + ReadTag(data, seed.StartOffset).size == feature.native_offset
            and seed.EndOffset <= feature.native_end and feature.name == ReadNativeName(seed),
            "fillet seed does not bind to the actual extrusion root")
    saved = [(node.ClassValue.NameValue, SeedSurfaceKey(node)) for node in nodes.values()
             if isinstance(node, ArchiveNode) and node.StartOffset > seed.StartOffset
             and node.EndOffset is not None and node.EndOffset <= seed.EndOffset
             and node.ClassValue.NameValue in {surface["class"] for surface in surfaces}]
    Require(all((row["class"], SurfaceKey(row)) in saved for row in surfaces),
            "fillet edge references do not correspond to saved seed face identities")
    profile, = ReadParents(seed)
    Require(profile.ClassValue.NameValue == "moProfileFeature_c" and NativeNodeId(profile) == operation.profile_id,
            "fillet seed is missing its exact profile root")
    sketch = RequireNative(profile.FieldsValue["pd_f80"], "sgSketch")
    local, corner = SeedCorner(sketch, selector["side_surfaces"])
    part = RequireNative(nodes[selector["selected_component"]["local_part"]], "moPart_c")
    features = {NativeNodeId(node): node for node in nodes.values() if isinstance(node, ArchiveNode)
                and node.ClassValue.NameValue == "moRefPlane_c" and node.FieldsValue.get("f08", -1) > 0}
    frame = ReadPrismFrame(profile, part, features, FrontOnly=False)
    end = RequireNative(seed.FieldsValue["f818"], "moEndSpec_c")
    state = ReadDirections(data, operation, feature, end.StartOffset, end.EndOffset, end)
    fields = end.FieldsValue
    Require(not state["symmetric"] and not state["both_directions"] and state["first_end_condition"] == 0
            and Node(fields["f140"], "moFromEndSpec_c")["t"] == 0
            and all(fields[key] is None for key in ("f138", "f90", "fc8", "fd0"))
            and all(fields[key] == 0 for key in ("fa0", "fb8", "fbc", "fc0", "fc4", "fb0", "fb4", "f12c", "f130"))
            and all(not Items(fields[key]) for key in ("f28", "f48", "fe0", "f100")),
            "fillet seed is outside perpendicular undrafted blind extent")
    depth = Depth(end, data, "f18", stream)
    u, v = (value * 1000 for value in local)
    origin = [getattr(frame.origin, k) + u * getattr(frame.x_axis, k) + v * getattr(frame.y_axis, k)
              for k in ("x", "y", "z")]
    height = depth["millimetres"] * (-1 if state["reverse_direction"] else 1)
    cap = [value + height * getattr(frame.z_axis, k) for value, k in zip(origin, ("x", "y", "z"), strict=True)]
    return dict(producer_id=seed_id, producer_name=feature.name, profile_id=NativeNodeId(profile),
                profile_point_slot=corner, endpoints_mm=[origin, cap],
                sketch_range=[sketch.StartOffset, sketch.EndOffset], depth=depth)


def Extract(raw, owner_id):
    from FilletRadiusOwner import Extract as ReadRadius
    from FilletTangentPropagation import Context
    from UpToPlaneEnd import STREAM
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative

    radius = ReadRadius(raw, owner_id)
    proof = radius["radius"]["provenance"]
    archive = SldprtArchive.from_bytes(raw)
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    node, prefix = Context(archive, data, proof["feature_offset"], proof["feature_end"])
    nodes = {index: value.EntryValue for index, value in prefix.MapValue.EntryMap.items()}
    selector = ReadSelector(data, node, prefix, proof)
    geometry = Endpoints(data, model, nodes, selector, STREAM)
    return dict(owner_id=owner_id, owner_name=radius["owner_name"], stream=STREAM,
                selected_edge=dict(geometry, **selector), tangent_propagation=radius["tangent_propagation"])


def Project(path, source_sha256, owner_id):
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  publication=False, native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working fillet selector source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working fillet selector source changed during decode")
        return dict(result, status="provisional_selected_edge", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError, IndexError, OverflowError) as error:
        return dict(result, reason=str(error)[:240])
