# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

from math import fsum

from NativeAcceptance.NeutralSemantics import Scalar
from NativeAcceptance.SolidWorksProjection import ExtrudeDirection


BOSS_FRAME_FIELDS = frozenset({
    "feature_tree", "configuration", "body_count", "support", "origin_mm", "axes",
    "world_curves_mm", "volume_mm3", "centroid_mm", "depth_mm", "end_condition",
    "reversed", "symmetric", "profile_owner", "depth_parameter_owner",
    "depth_parameter_mm", "direction", "centroid_depth_mm",
})


def CompareBossFrame(document, features, observed, sketch, normal, names, compare):
    from interchange.Features.FeatureExtrude import ExtrudeFeature

    boss, = [item for item in features if item["type"] == "Extrusion" and not item["suppressed"]]
    operation = boss["operation"]
    if operation["end_condition"] != 0 or operation["both_directions"] is not False:
        raise ValueError("only single-sided blind bosses are supported")
    depth = operation["depth_m"] * 1000
    size, = [row for row in boss["dimensions"] if row["name"] == "depth_mm"]
    parameter_name = size["name"] + "@" + boss["name"]
    steps = [step for step in document.feature_timeline if step.name == boss["name"]]
    step = steps[0] if len(steps) == 1 else None
    typed = step is not None and isinstance(step.definition, ExtrudeFeature)
    feature = step.definition if typed else None
    profile = next((row.name for row in document.sketches if typed and row.id == step.sketch_id), None)
    owned = [p for p in document.parameters if typed and p.id in step.parameter_ids and p.owner_id == step.id]
    sign = -1 if operation["reverse_direction"] else 1
    direction = [sign * component for component in normal]
    # The supported principal planes all pass through the model origin.
    # A straight boss centroid lies halfway through the depth along the signed normal.
    displacement = fsum(axis * component for axis, component in zip(direction, observed["center_of_mass_mm"], strict=True))
    compare("depth_mm", Scalar(feature.length) if typed else None, depth)
    compare("end_condition", feature.end_condition.value if typed else None, "blind")
    compare("reversed", feature.reversed if typed else None, operation["reverse_direction"])
    compare("symmetric", feature.symmetric if typed else None, operation["both_directions"])
    compare("profile_owner", profile, sketch["name"])
    compare("depth_parameter_owner", [names[p.id] for p in owned], [parameter_name])
    compare("depth_parameter_mm", Scalar(owned[0].value) if len(owned) == 1 else None, size["system_value"] * 1000)
    compare("direction", ExtrudeDirection(step, document) if typed else None, direction)
    compare("centroid_depth_mm", depth / 2, displacement)


def BindBossFrame(document, checks, unresolved):
    if not BOSS_FRAME_FIELDS <= {row["field"] for row in checks if row["status"] == "passed"}:
        return []
    steps = document["feature_timeline"]["$tuple"]
    owners = [
        (index, row) for index, row in enumerate(steps)
        if (row.get("definition") or {}).get("$type") == "ExtrusionFeature"
    ]
    if len(owners) != 1:
        return []
    index, step = owners[0]
    path = f"/feature_timeline/$tuple/{index}/definition"
    issue = {"path": path, "reason": "direction_frame_operation_require_independent_evidence"}
    if issue not in unresolved:
        return []
    issue["reason"] = "extrusion_operation_options_require_independent_evidence"
    return [{
        "path": path,
        "feature_id": step["id"],
        "status": "measured_fields_match",
        "checks": sorted(BOSS_FRAME_FIELDS),
    }]
