# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import fsum

from NativeAcceptance.CompareDocument import SameValues, UnorderedEqual
from NativeAcceptance.NeutralSemantics import World


def LocalPoint(point):
    return [point.x, point.y, 0.0]


def Loop(sketch):
    if not sketch or len(sketch.closed_profile_entity_ids) != 1:
        return None
    ids, = sketch.closed_profile_entity_ids
    lines = [item for item in sketch.entities if item.kind.value == "line"]
    by_id = {item.id: item for item in lines}
    if (len(ids) != 4 or len(lines) != 4 or len(set(ids)) != 4 or set(ids) != set(by_id)
            or any(item.construction for item in lines)):
        return None
    edges = [by_id[key].geometry for key in ids]
    if not all(SameValues(LocalPoint(a.end), LocalPoint(b.start))
               for a, b in zip(edges, edges[1:] + edges[:1])):
        return None
    return by_id, edges


def DrivingPairs(sketch, lines, names, measured):
    pairs = []
    for constraint in sketch.constraints:
        if constraint.kind != "distance":
            continue
        key = names.get(constraint.parameter_id)
        if (key not in measured or not constraint.driving or constraint.suppressed
                or len(constraint.references) != 2):
            return None
        first, second = constraint.references
        if (first.entity_id != second.entity_id or first.entity_id not in lines
                or {first.point, second.point} != {"start", "end"}):
            return None
        edge = lines[first.entity_id].geometry
        ends = sorted([LocalPoint(edge.start), LocalPoint(edge.end)])
        pairs.append(dict(dimension=key, endpoints=ends))
    return pairs


def NativePairs(native, measured):
    pairs = []
    for relation in native["relations"]:
        if relation["type"] != 1:
            continue
        if relation["entity_types"] != [2, 2] or len(relation["entities"]) != 2:
            raise ValueError("unrecognized native distance operands")
        points = [point["point_local_mm"] for point in relation["entities"]]
        ends = sorted(points)
        if [0, 0, 0] not in points or not all(len(point) == 3 and point[2] == 0 for point in points):
            raise ValueError("expected principal-plane corner distances")
        x, y, _ = points[1] if points[0] == [0, 0, 0] else points[0]
        matrix = native["model_to_sketch_transform"][:9]
        if matrix == [1, 0, 0, 0, 1, 0, 0, 0, 1]:
            width, height = x, y
        elif matrix == [0, 0, 1, 0, 1, 0, -1, 0, 0]:
            width, height = y, -x
        else:
            raise ValueError("unsupported rectangle plane")
        if width > 0 and height == 0:
            key = "width_mm@" + native["name"]
        elif height > 0 and width == 0:
            key = "height_mm@" + native["name"]
        else:
            raise ValueError("ambiguous native distance axis")
        if not SameValues(measured.get(key), width + height):
            raise ValueError("native driving length disagrees with distance operands")
        pairs.append(dict(dimension=key, endpoints=ends))
    if len(pairs) != 2 or len(measured) != 2 or {row["dimension"] for row in pairs} != set(measured):
        raise ValueError("expected one width and one height")
    return pairs


def RectangleProof(compare, sketch, native, frame, names, measured):
    expected = NativePairs(native, measured)
    if native["region_count"] != 1 or native["section_area_mm2"] <= 0:
        raise ValueError("expected a single measured rectangle region")
    loop = Loop(sketch)
    compare("rectangle_closed_region", int(loop is not None), native["region_count"])
    area, center, bindings = None, None, None
    if loop and frame:
        lines, edges = loop
        area = abs(fsum(e.start.x * e.end.y - e.end.x * e.start.y for e in edges)) / 2
        corners = [World(edge.start, frame) for edge in edges]
        center = [fsum(values) / 4 for values in zip(*corners)]
        bindings = DrivingPairs(sketch, lines, names, measured)
    compare("rectangle_area_mm2", area, native["section_area_mm2"])
    compare("rectangle_center_world_mm", center, native["section_center_world_mm"])
    compare("rectangle_driving_pairs", bindings, expected,
            lambda left, right: UnorderedEqual(left, right, unique=True))
