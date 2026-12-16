# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from NativeAcceptance.NeutralSemantics import Scalar, Vector
from NativeAcceptance.SolidWorksProjection import ExtrudeDirection


EXTRUSION_RECIPES = {
    "extrude-midplane": (6, False, 0),
    "extrude-offset-start": (0, False, 3),
    "extrude-two-direction": (0, True, 0),
}
END_CONDITIONS = {0: "blind", 6: "mid_plane"}


def CompareExtrusion(compare, document, observed, features, recipe):
    end, both, start = EXTRUSION_RECIPES[recipe]
    boss, = [feature for feature in features if feature["type"] == "Extrusion"]
    native = boss["operation"]
    if (
        native["kind"] != "extrude"
        or native["end1"] != end
        or native["end2"] != 0
        or native["both_directions"] is not both
        or native["from_type"] != start
        or native["thin"] is not False
        or native["merge"] is not False
        or type(native["reverse_direction"]) is not bool
        or type(native["offset_reverse"]) is not bool
        or (not both and native["depth2_m"] != 0)
        or (not start and (native["offset_m"] != 0 or native["offset_reverse"]))
    ):
        raise ValueError("native extrusion does not match the bounded recipe")

    native_sketch, = observed["sketches"]
    transform = native_sketch["model_to_sketch_transform"]
    if len(transform) != 16 or transform[9:] != [0, 0, 0, 1, 0, 0, 0]:
        raise ValueError("only origin-based principal sketch frames are supported")
    axes = [transform[index:9:3] for index in range(3)]
    compare("sketch_count", len(document.sketches), 1)
    step, = [item for item in document.feature_timeline if item.name == boss["name"]]
    sketch = next((item for item in document.sketches if item.id == step.sketch_id), None)
    plane = next(
        (item for item in document.support_planes if sketch and item.id == sketch.support_plane_id),
        None,
    )
    frame = plane.transform if plane else None
    compare("profile_owner", sketch.name if sketch else None, native_sketch["name"])
    compare("support", plane.name if plane else None, native_sketch["support_name"])
    compare("origin_mm", Vector(frame.origin) if frame else None, [0, 0, 0])
    compare("axes", [Vector(a) for a in (frame.x_axis, frame.y_axis, frame.z_axis)] if frame else None, axes)
    compare("operation", step.operation.value, "create")

    from interchange import ExtrusionFeature

    definition = step.definition
    if not isinstance(definition, ExtrusionFeature):
        compare("extrusion_definition", False, True)
        return
    compare("depth_mm", Scalar(definition.length), 1000 * native["depth1_m"])
    compare("end_condition", getattr(definition.end_condition, "value", definition.end_condition), END_CONDITIONS[end])
    compare("symmetric", definition.symmetric, end == 6)
    compare("reversed", definition.reversed, native["reverse_direction"])
    sign = -1 if native["reverse_direction"] else 1
    compare("direction", ExtrudeDirection(step, document), [sign * component for component in axes[2]])
    compare("both_directions", definition.second_end_condition is not None, both)
    compare("has_second_length", definition.second_length is not None, both)
    if both:
        compare("second_depth_mm", Scalar(definition.second_length), 1000 * native["depth2_m"])
        compare("second_end_condition", getattr(definition.second_end_condition, "value", definition.second_end_condition), END_CONDITIONS[0])
    compare("has_start_offset", definition.offset is not None, bool(start))
    if start:
        sign = -1 if native["offset_reverse"] else 1
        compare("start_offset_mm", Scalar(definition.offset), sign * 1000 * native["offset_m"])
    compare("has_second_offset", definition.second_offset is not None, False)
