# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import pi

from NativeAcceptance.CatalogueReadback.CircleConstraints import DecodedRelations, NativeRelations
from NativeAcceptance.CatalogueReadback.RectangleProof import RectangleProof
from NativeAcceptance.CatalogueReadback.ExtrusionReadback import EXTRUSION_RECIPES, CompareExtrusion
from NativeAcceptance.CompareDocument import SameValues, UnorderedEqual
from NativeAcceptance.NeutralSemantics import ParameterNames, Scalar, Vector, World
from NativeAcceptance.SolidWorksProjection import ExtrudeDirection, FeatureRows, NativeRows


def DecodedCurves(sketch, frame):
    curves = []
    for item in sketch.entities:
        geometry = item.geometry
        if item.kind.value == "point":
            continue
        if item.kind.value == "circle":
            shape = {"center": World(geometry.center, frame), "radius": geometry.radius}
        elif item.kind.value == "line":
            shape = {"ends": sorted([World(geometry.start, frame), World(geometry.end, frame)])}
        else:
            return None
        curves.append({**shape, "construction": item.construction})
    return curves


def NativeCurves(sketch):
    curves = []
    for item in sketch["entities"]:
        if item["type"] == 1:
            shape = {"center": item["center_world_mm"], "radius": item["radius_mm"]}
        elif item["type"] == 0:
            shape = {"ends": sorted([item["start_world_mm"], item["end_world_mm"]])}
        else:
            raise ValueError("unrecognized native sketch segment")
        curves.append({**shape, "construction": item["construction"]})
    return curves


def CompareReadback(document, observed, recipe):
    checks = []

    def compare(field, decoded, native, match=SameValues):
        if decoded is None or native is None:
            status = "unavailable"
        else:
            status = "passed" if match(decoded, native) else "failed"
        checks.append(dict(field=field, decoded=decoded, native=native, status=status))

    features = NativeRows({"features": observed["feature_tree"]})
    compare("feature_tree", FeatureRows(document), [
        {key: item[key] for key in ("name", "type", "suppressed")} for item in features
    ])
    compare("configuration", [c.name for c in document.configurations if c.active],
            [observed["configuration"]])
    compare("body_count", len(document.bodies), observed["body_count"])
    if recipe in EXTRUSION_RECIPES:
        CompareExtrusion(compare, document, observed, features, recipe)
        return checks
    names = ParameterNames(document, "solidworks")
    measured = {}
    for feature in features:
        for dim in feature["dimensions"]:
            key = dim["name"] + "@" + feature["name"]
            if key in measured or dim["driven_state"] != 2 or not dim["name"].endswith("_mm"):
                raise ValueError("ambiguous or unsupported native driving dimension")
            measured[key] = 1000 * dim["system_value"]
    if not measured:
        raise ValueError("missing measured driving dimensions")
    compare("driving_dimensions_mm", sorted(names.values()), sorted(measured))
    for parameter in document.parameters:
        key = names[parameter.id]
        compare(key + ".kind", parameter.value.kind.value, "length")
        compare(key, Scalar(parameter.value), measured.get(key))
        compare(key + ".role", parameter.role.value, "driving")
    compare("sketch_count", len(document.sketches), len(observed["sketches"]))
    if len(observed["sketches"]) != 1:
        raise ValueError("expected one measured sketch")
    native = observed["sketches"][0]
    sketch = document.sketches[0] if len(document.sketches) == 1 else None
    plane = next((p for p in document.support_planes if sketch and p.id == sketch.support_plane_id), None)
    compare("sketch_name", sketch.name if sketch else None, native["name"])
    compare("support", plane.name if plane else None, native["support_name"])
    transform = native["model_to_sketch_transform"]
    if len(transform) != 16 or transform[9:] != [0, 0, 0, 1, 0, 0, 0]:
        raise ValueError("only principal-plane frames are supported")
    axes = [transform[i:9:3] for i in range(3)]
    frame = plane.transform if plane else None
    compare("origin_mm", Vector(frame.origin) if frame else None, [0, 0, 0])
    compare("axes", [Vector(a) for a in (frame.x_axis, frame.y_axis, frame.z_axis)] if frame else None, axes)
    compare("world_curves_mm", DecodedCurves(sketch, frame) if frame else None, NativeCurves(native),
            lambda left, right: UnorderedEqual(left, right, unique=True))
    if recipe == "P01":
        RectangleProof(compare, sketch, native, frame, names, measured)
    if recipe == "P02":
        circles = [e for e in sketch.entities if e.kind.value == "circle"] if sketch else []
        circle = circles[0] if len(circles) == 1 else None
        compare("section_area_mm2", pi * circle.geometry.radius**2 if circle else None, native["section_area_mm2"])
        compare("closed_profile", bool(circle and sketch.closed_profile_entity_ids == ((circle.id,),)),
                native["region_count"] == 1)
        diameters = [c for c in sketch.constraints if c.kind == "diameter"] if sketch else []
        constrained = (len(diameters) == 1 and diameters[0].driving and not diameters[0].suppressed
                       and len(diameters[0].references) == 1 and circle is not None
                       and diameters[0].references[0].entity_id == circle.id
                       and names.get(diameters[0].parameter_id) == "diameter_mm@" + native["name"])
        compare("circle_diameter_binding", constrained, "diameter_mm@" + native["name"] in measured)
        compare("circle_relations", DecodedRelations(sketch, circle) if circle else None,
                NativeRelations(native), lambda left, right: UnorderedEqual(left, right, unique=True))
    if recipe == "P03":
        body = document.bodies[0] if len(document.bodies) == 1 else None
        compare("volume_mm3", body.topology.volume if body else None, observed["volume_mm3"])
        compare("centroid_mm", body.attributes.get("solidworks.body_centroid_mm") if body else None,
                observed["center_of_mass_mm"])
        boss, = [f for f in features if f["type"] == "Extrusion"]
        operation = boss["operation"]
        if operation["end_condition"] != 0 or operation["both_directions"] is not False:
            raise ValueError("only single-sided blind bosses are supported")
        steps = [step for step in document.feature_timeline if step.name == boss["name"]]
        step = steps[0] if len(steps) == 1 else None
        feature = step.definition if step else None
        typed = getattr(feature, "length", None) is not None
        compare("depth_mm", Scalar(feature.length) if typed else None, operation["depth_m"] * 1000)
        compare("end_condition", feature.end_condition.value if typed else None, "blind")
        compare("reversed", feature.reversed if typed else None, operation["reverse_direction"])
        compare("symmetric", feature.symmetric if typed else None, False)
        sign = -1 if operation["reverse_direction"] else 1
        compare("direction", ExtrudeDirection(step, document) if typed else None,
                [sign * x for x in axes[2]])
    return checks
