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
    count = len(tables.edge_uses)
    if not 1 <= count <= 256 or len(tables.coedges) != 2 * count or len(tables.curves) != count:
        raise ValueError("unsupported wire edge count")
    outgoing, incoming, carriers = {}, set(), set()
    for edge in tables.edge_uses.values():
        first = tables.coedges[edge.references[0]]
        second = tables.coedges[first.references[5]]
        if first.reversed:
            first, second = second, first
        if (first.reversed or not second.reversed or edge.references[0] not in (first.attribute, second.attribute)
                or first.references[5:7] != (second.attribute, edge.attribute)
                or second.references[5:7] != (first.attribute, edge.attribute)):
            raise ValueError("wire fins do not form one opposite pair")
        a, b, key = GetEdgeUseMut(tables, first, edge.attribute, {})
        if a == b or GetEdgeUseMut(tables, second, edge.attribute, {}) != (b, a, key):
            raise ValueError("inconsistent wire vertices")
        if a in outgoing or b in incoming or key in carriers or not isinstance(tables.curves[key], LineCurve):
            raise ValueError("wire branch or repeated carrier")
        outgoing[a] = (b, edge.attribute, key)
        incoming.add(b)
        carriers.add(key)
    start, = outgoing.keys() - incoming
    vertices = [start]
    segments = []
    while vertices[-1] in outgoing:
        b, edge_id, key = outgoing.pop(vertices[-1])
        vertices.append(b)
        segments.append((edge_id, key))
    if outgoing or len(vertices) != count + 1:
        raise ValueError("disconnected wire")
    points, refs, _, _ = VertexPointData(tables, vertices, {})
    unresolved = sorted(tables.points.keys() - set(refs.values()))
    if (count == 1 and unresolved) or len(set(refs.values())) != len(vertices) or any(
            tables.points[refs[v]].references[1] != v for v in vertices):
        raise ValueError("wire endpoints lack reciprocal point references")

    def xyz(v):
        return [v.x, v.y, v.z]

    path = [xyz(points[v]) for v in vertices]
    errors = [carrier_error(tables.curves[key], path[i:i + 2], xyz) for i, (_, key) in enumerate(segments)]
    result = dict(schema=header.schema, carrier_error_mm=max(errors), vertices=vertices,
                  unresolved_vertex_rows=sorted(tables.vertex_uses.keys() - set(vertices)))
    if count == 1:
        return dict(result, endpoints_mm=path, edge=segments[0][0], curve=segments[0][1])
    return dict(result, path_mm=path, unresolved_point_rows=unresolved, segments=[dict(edge=e, curve=k) for e, k in segments])


def carrier_error(curve, endpoints, xyz):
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
    return max(residuals)


def inter_frame_size(segments):
    return 38 + 100 * segments


def inspect(data, bounds):
    from convert.Geometry.ParaFraming import KWrapperMagic

    start, end = bounds
    if not 0 <= start < end <= len(data):
        raise ValueError("invalid curve tail bounds")
    tail = data[start:end]
    first = frame(tail, 0)
    wire = line(first.Data)
    vertices = len(wire["vertices"])
    if first.End + 14 > len(tail) or unpack_from("<I", tail, first.End + 10)[0] != vertices:
        raise ValueError("inter-frame word differs from open wire vertex count")
    offset = first.End + inter_frame_size(vertices - 1)
    if tail.find(KWrapperMagic, first.End) != offset + 10:
        raise ValueError("second curve frame differs from wire roster boundary")
    second = frame(tail, offset)
    if tail.find(KWrapperMagic, second.End) != -1 or first.Data != second.Data:
        raise ValueError("ambiguous or conflicting curve frames")
    return dict(status="held", owner_binding="unverified", expanded_sha256=sha256(first.Data).hexdigest(),
                expanded_bytes=len(first.Data), frames=[[start, start + first.End], [start + offset, start + second.End]],
                gaps=[[start + first.End, start + offset], [start + second.End, end]], **wire)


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
    count = len(geometry.get("segments", [None]))
    if not 1 <= count <= 256 or right - left != inter_frame_size(count):
        raise ValueError("unsupported inter-frame span")
    alias = ArchiveCursor(data[:right], left + 18, cursor.NextIndex, classes, objects)

    def roster():
        if alias.ReadInts("<H") != (count,) or alias.ReadInts("<" + "I" * count) != tuple(range(1, count + 1)):
            raise ValueError("inter-frame ordinal roster differs")

    roster()
    if alias.ReadInts("<H") != (count,):
        raise ValueError("inter-frame component count differs")
    spans = []
    for _ in range(count):
        start = alias.Offset
        alias.TakePointer(("moCompFace_c",), KClassRefKind, CompactOnly=True)
        _, owner = ReadLocalPart(alias, 19000)
        if owner != part or alias.ReadInts("<B") != (0,):
            raise ValueError("inter-frame component is not local")
        _, _, ref = alias.TakePointer(("moFaceRef_c",), KObjectRefKind, CompactOnly=True)
        alias.ReadNull()
        if ref != component["occurrence"]["object_index"] or alias.Offset != start + 92:
            raise ValueError("inter-frame face alias differs")
        spans.append([start, alias.Offset])
    roster()
    if alias.Offset != right - 14:
        raise ValueError("inter-frame roster boundary differs")
    return dict(status="held", allocation_continuity="unverified", face_object=ref, part_object=owner,
                unread=[[left, left + 18], [alias.Offset, right]],
                **(dict(span=spans[0]) if count == 1 else dict(spans=spans)))


def compare(options, evidence):
    """Compare only an authored path in an XY-parallel plane projected normally onto a block cap."""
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
    path = sketch["points_mm"]
    multi = "path_mm" in evidence
    if multi:
        heights = {"Front Plane": 0}
        for step in op["setup"]:
            if step["kind"] == "plane":
                offset = step["offset_mm"]
                if step["name"] in heights or type(offset) not in (int, float) or not isfinite(offset) or offset <= 0:
                    raise ValueError("unsupported nested plane")
                heights[step["name"]] = heights[step["from"]] + offset
            elif step["plane"] not in heights:
                raise ValueError("sketch precedes its support")
        z = heights[plane["name"]]
        if len(path) < 3 or len(path) != len(evidence["segments"]) + 1:
            raise ValueError("wire segment count differs from sketch")
    else:
        if len(path) != 2 or plane["from"] != "Front Plane":
            raise ValueError("expected one line on a direct offset")
        z = plane["offset_mm"]
    if (op["member"] != "InsertProjectedSketch2" or seed["kind"] != "block"
            or normal not in ([0, 0, 1], [0, 0, -1])
            or any(len(p) != 3 or p[2] != z or not 0 < p[0] < seed["width_mm"]
                   or not 0 < p[1] < seed["depth_mm"] for p in path)
            or len(set(map(tuple, path))) != len(path)
            or not all(type(x) in (float, int) and isfinite(x) for pt in path for x in pt)):
        raise ValueError("outside block projection comparison")
    height = seed["height_mm"]
    ends = evidence["path_mm" if multi else "endpoints_mm"]
    if any(len(p) != 3 or not all(isfinite(x) for x in p) for p in ends):
        raise ValueError("invalid wire path")

    def error(z):
        target = [[p[0], p[1], z] for p in path]
        return min(max(dist(x, y) for x, y in zip(pair, target, strict=True))
                   for pair in (ends, ends[::-1]))

    requested, opposite = (height, 0) if normal[2] > 0 else (0, height)
    selected, control = error(requested), error(opposite)
    return dict(source=source, requested_error_mm=selected, opposite_error_mm=control,
                distinguishes_cap=selected <= 1e-6 < control)
