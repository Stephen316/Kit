# SPDX-License-Identifier: MIT
"""Inspect conditional Parasolid wire frames without publishing native geometry."""
from hashlib import sha256
from math import dist, hypot, isfinite
from struct import unpack_from


def frame(data, offset):
    from convert.Geometry.ParaFraming import KWrapperMagic
    from convert.Geometry.ReadParaSection import ReadEmptyFrame

    if offset < 0 or offset + 10 + len(KWrapperMagic) + 8 > len(data):
        raise ValueError("truncated curve frame")
    flag, outer, inner_flag, inner = unpack_from("<BIBI", data, offset)
    end = offset + 5 + outer
    if flag or inner_flag or outer != inner + 5 or end > len(data):
        raise ValueError("curve frame length or flags differ")
    raw, compressed = unpack_from("<II", data, offset + 10 + len(KWrapperMagic))
    if not 0 < raw <= 1 << 20 or inner != len(KWrapperMagic) + 8 + compressed + 8:
        raise ValueError("unsupported curve frame size")
    section = ReadEmptyFrame(data, offset + 6, raw)
    if section is None or section.End != end or section.CompressedSize != compressed:
        raise ValueError("invalid single-member curve frame")
    return section


def line(payload):
    from convert.Geometry.Parasolid import (
        GetEdgeUseMut, KTerminalFinSchema, ParaHeaderData, ScanPartRecords, VertexPointData,
    )
    from interchange.brep.Curves.BrepCurves import LineCurve

    header = ParaHeaderData(payload)
    if not header or header.schema != KTerminalFinSchema:
        raise ValueError("unsupported wire schema")
    tables = ScanPartRecords(payload[header.body_offset:], TerminalFinVertices=True)
    if not tables or tables.bridges or tables.loops or tables.surfaces:
        raise ValueError("expected an isolated wire")
    edge, = tables.edge_uses.values()
    first, second = sorted(tables.coedges.values(), key=lambda row: row.reversed)
    if (first.reversed or not second.reversed or edge.references[0] not in tables.coedges
            or first.references[5:7] != (second.attribute, edge.attribute)
            or second.references[5:7] != (first.attribute, edge.attribute)):
        raise ValueError("wire fins do not form one opposite pair")
    a, b, key = GetEdgeUseMut(tables, first, edge.attribute, {})
    if a == b or GetEdgeUseMut(tables, second, edge.attribute, {}) != (b, a, key):
        raise ValueError("inconsistent wire vertices")
    curve, = tables.curves.values()
    if not isinstance(curve, LineCurve) or tables.curves[key] is not curve:
        raise ValueError("expected a single line carrier")
    points, refs, _, _ = VertexPointData(tables, [a, b], {})
    if set(refs.values()) != tables.points.keys() or len(tables.points) != 2 or any(
            tables.points[refs[v]].references[1] != v for v in (a, b)):
        raise ValueError("wire endpoints lack reciprocal point references")

    def xyz(v):
        return [v.x, v.y, v.z]

    endpoints = [xyz(points[v]) for v in (a, b)]
    direction = xyz(curve.direction)
    origin = xyz(curve.origin)
    if (not all(isfinite(x) for row in [*endpoints, direction, origin] for x in row)
            or dist(*endpoints) == 0 or abs(hypot(*direction) - 1) > 1e-9):
        raise ValueError("invalid line geometry")
    residuals = []
    for point in endpoints:
        t = sum((x - y) * z for x, y, z in zip(point, origin, direction))
        residuals.append(dist(point, [y + t * z for y, z in zip(origin, direction)]))
    if not max(residuals) <= 1e-6:
        raise ValueError("wire endpoints off carrier")
    return dict(schema=header.schema, endpoints_mm=endpoints, carrier_error_mm=max(residuals),
                edge=edge.attribute, curve=key, vertices=[a, b], unresolved_vertex_rows=sorted(
                    tables.vertex_uses.keys() - {a, b}))


def inspect(data, bounds):
    from convert.Geometry.ParaFraming import KWrapperMagic

    start, end = bounds
    if not 0 <= start < end <= len(data):
        raise ValueError("invalid curve tail bounds")
    tail = data[start:end]
    first = frame(tail, 0)
    marker = tail.find(KWrapperMagic, first.End)
    if marker < first.End + 10:
        raise ValueError("missing second curve frame")
    offset = marker - 10
    second = frame(tail, offset)
    if tail.find(KWrapperMagic, second.End) != -1 or first.Data != second.Data:
        raise ValueError("ambiguous or conflicting curve frames")
    return dict(status="held", owner_binding="unverified", expanded_sha256=sha256(first.Data).hexdigest(),
                expanded_bytes=len(first.Data), frames=[[start, start + first.End], [start + offset, start + second.End]],
                gaps=[[start + first.End, start + offset], [start + second.End, end]], **line(first.Data))


def repeated_face(data, maps, part, face, geometry):
    """Test the inter-frame alias assuming neither skipped prefix allocates objects."""
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, KObjectRefKind
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
    from convert.adapters.solidworks.Container.LocalFrame import ReadLocalPart
    from convert.adapters.solidworks.Resolved.Support.FaceSupport import ReadCompFace

    entries = maps.EntryMap
    classes = {i: row.EntryValue.NameValue for i, row in entries.items()
               if isinstance(row.EntryValue, RuntimeClass) and row.EntryValue.SchemaValue == 1}
    objects = {i: row.EntryValue.ClassValue.NameValue for i, row in entries.items()
               if isinstance(row.EntryValue, ArchiveNode)}
    start, end = face["array_span"]
    cursor = ArchiveCursor(data[:end], start, maps.CounterValue, classes, objects)
    cursor.TakePointer(("suObArray",), KDefinitionKind, CompactOnly=True)
    if cursor.ReadInts("<H") != (1,):
        raise ValueError("ambiguous component array")
    component = ReadCompFace(cursor, 19000, part)
    if cursor.Offset != end:
        raise ValueError("component array boundary differs")
    left, right = geometry["gaps"][0]
    if right - left != 138:
        raise ValueError("unsupported inter-frame span")
    alias = ArchiveCursor(data[:right], left + 26, cursor.NextIndex, classes, objects)
    alias.TakePointer(("moCompFace_c",), KClassRefKind, CompactOnly=True)
    _, owner = ReadLocalPart(alias, 19000)
    if owner != part or alias.ReadInts("<B") != (0,):
        raise ValueError("inter-frame component is not local")
    _, _, ref = alias.TakePointer(("moFaceRef_c",), KObjectRefKind, CompactOnly=True)
    alias.ReadNull()
    if ref != component["occurrence"]["object_index"] or alias.Offset != right - 20:
        raise ValueError("inter-frame face alias differs")
    return dict(status="held", allocation_continuity="unverified", face_object=ref,
                part_object=owner, span=[left + 26, alias.Offset],
                unread=[[left, left + 26], [alias.Offset, right]])


def compare(options, evidence):
    """Compare only an authored line in an XY-parallel plane projected normally onto a block cap."""
    program = options["program"]
    op, seed = program["operation"], program["seed"]
    if (options["basis"] != "XY" or options["direction"] != 1 or options["variant"] != "baseline"
            or program["schema"] != 1 or program["bindings"] or program["edits"] or program["variants"]
            or program["profile"] is not None or op["owner"] != "IModelDoc2"
            or op["kind"] != "feature_insert" or op["type"] != "RefCurve"
            or op["definition"] != "IProjectionCurveFeatureData" or op["controls"]
            or op["arguments"] != {"Reverse": 0} or op["readback"] != {"Reverse": False}
            or [(s["kind"], s["mark"]) for s in op["selections"]] != [("feature", 0), ("face", 0)]
            or any(s["kind"] not in ("plane", "polyline_sketch") for s in op["setup"])
            or len({s["name"] for s in op["setup"]}) != len(op["setup"])
            or set(seed) != {"kind", "width_mm", "depth_mm", "height_mm"}
            or any(type(seed[k]) not in (int, float) or not isfinite(seed[k]) or seed[k] <= 0
                   for k in ("width_mm", "depth_mm", "height_mm"))):
        raise ValueError("unsupported projected wire configuration")
    source, = [s["name"] for s in op["selections"] if s["kind"] == "feature"]
    normal, = [s["normal"] for s in op["selections"] if s["kind"] == "face"]
    sketch, = [s for s in op["setup"] if s["kind"] == "polyline_sketch" and s["name"] == source]
    plane, = [s for s in op["setup"] if s["kind"] == "plane" and s["name"] == sketch["plane"]]
    a, b = sketch["points_mm"]
    if (op["member"] != "InsertProjectedSketch2" or seed["kind"] != "block"
            or plane["from"] != "Front Plane" or normal not in ([0, 0, 1], [0, 0, -1])
            or any(len(p) != 3 or p[2] != plane["offset_mm"]
                   or not 0 < p[0] < seed["width_mm"] or not 0 < p[1] < seed["depth_mm"] for p in (a, b))
            or a == b or not all(isfinite(x) for pt in (a, b) for x in pt)):
        raise ValueError("outside single line block projection comparison")
    height = seed["height_mm"]
    ends = evidence["endpoints_mm"]

    def error(z):
        target = [[p[0], p[1], z] for p in (a, b)]
        return min(max(dist(x, y) for x, y in zip(pair, target, strict=True))
                   for pair in (ends, ends[::-1]))

    requested, opposite = (height, 0) if normal[2] > 0 else (0, height)
    selected, control = error(requested), error(opposite)
    return dict(source=source, requested_error_mm=selected, opposite_error_mm=control,
                distinguishes_cap=selected <= 1e-6 < control)
