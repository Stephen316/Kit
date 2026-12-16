# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

def NativeRelations(sketch):
    rows = []
    for relation in sketch["relations"]:
        if relation["type"] == 9 and relation["entity_types"] == [2, 2]:
            rows.append(dict(kind="coincident", points=[
                dict(id=point["id"], local_mm=point["point_local_mm"])
                for point in relation["entities"]
            ]))
        elif relation["type"] == 15 and relation["entity_types"] == [4]:
            rows.append(dict(kind="diameter", segments=[
                dict(type=segment["segment_type"], id=segment["id"])
                for segment in relation["entities"]
            ]))
        else:
            raise ValueError("unrecognized native circle relation")
    return rows


def CircleCoincidence(constraint, points, circle):
    if (len(constraint.references) != 2 or constraint.parameter_id is not None
            or constraint.attributes.get("native_code") != 9):
        return None
    origin, center = constraint.references
    origin_point = points.get(origin.entity_id)
    if (origin_point is None or origin.point or center.entity_id != circle.id
            or center.point != "center"
            or origin_point.attributes.get("native_origin_feature_id")
            != constraint.attributes.get("native_origin_feature_id")):
        return None
    identities = constraint.attributes.get("native_point_ids", ())
    if len(identities) != 2 or origin_point.attributes.get("native_point_id") != identities[0]:
        return None
    coordinates = (origin_point.geometry.point, circle.geometry.center)
    return dict(kind="coincident", points=[
        dict(id=list(identity), local_mm=[point.x, point.y, 0])
        for identity, point in zip(identities, coordinates, strict=True)
    ])


def CircleDiameter(constraint, circle):
    if (len(constraint.references) != 1 or constraint.references[0].entity_id != circle.id
            or constraint.references[0].point or constraint.parameter_id is None):
        return None
    return dict(kind="diameter", segments=[dict(type=1, id=[
        circle.attributes.get("native_member_index"),
        circle.attributes.get("native_segment_id"),
    ])])


def DecodedRelations(sketch, circle):
    rows = []
    points = {item.id: item for item in sketch.entities if item.kind.value == "point"}
    for constraint in sketch.constraints:
        if not constraint.driving or constraint.suppressed:
            return None
        if constraint.kind == "coincident":
            relation = CircleCoincidence(constraint, points, circle)
        elif constraint.kind == "diameter":
            relation = CircleDiameter(constraint, circle)
        else:
            return None
        if relation is None:
            return None
        rows.append(relation)
    return rows
