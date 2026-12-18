# SPDX-License-Identifier: MIT
"""Plan and score the fillet control with a smooth entry and a sharp exit."""

from math import cos, isfinite, pi, radians, sin, tan


SCHEMA = "kit-solidworks-tangent-fillet-boundary/1"
ANGLE = "exit_angle_deg"
CANDIDATES = ("stop_at_sharp_exit", "continue_after_tangent_entry")


def Geometry(request):
    width, height, depth, corner, radius = (request[key] for key in
        ("width_mm", "height_mm", "depth_mm", "corner_radius_mm", "fillet_radius_mm"))
    angle = request.get(ANGLE, 0)
    if type(angle) not in (int, float) or not isfinite(angle):
        raise ValueError("invalid tangent boundary exit angle")
    if request["schema"] == SCHEMA and not 18 <= angle <= 24:
        raise ValueError("tangent boundary exit angle must be between 18 and 24 degrees")
    drop = (width - corner) * tan(radians(angle))
    if height - drop < max(corner, 3 * radius):
        raise ValueError("tangent boundary continuation has insufficient clearance")
    return dict(exit_angle_deg=angle, exit_drop_mm=drop,
                continuation_origin_m=((width - corner) / 1000, height / 1000, depth / 1000),
                continuation_axis=(-cos(radians(angle)), -sin(radians(angle)), 0.),
                seed_volume_mm3=(width * height - corner * corner * (1 - pi / 4) - (width - corner) * drop / 2) * depth)


def BoundaryCylinder(params, requested, geometry):
    if not isinstance(params, list) or len(params) != 7 or not all(type(v) in (float, int) and isfinite(v) for v in params):
        return False
    x, y, z, ax, ay, az, radius = params
    sx, sy, sz = geometry["continuation_origin_m"]
    ux, uy, _ = geometry["continuation_axis"]
    expected = requested["fillet_radius_mm"] / 1000
    return (abs(radius - expected) <= 1e-8 and abs(z - (sz - expected)) <= 1e-8 and abs(az) < 1e-9
            and abs(abs(ax * ux + ay * uy) - 1) < 1e-9
            and abs((x - sx) * -uy + (y - sy) * ux - expected) < 1e-8)


def CornerBounds(bounds, requested):
    if not isinstance(bounds, list) or len(bounds) != 6 or not all(type(v) in (float, int) and isfinite(v) for v in bounds):
        return False
    width, height, depth, corner, radius = (requested[key] / 1000 for key in
        ("width_mm", "height_mm", "depth_mm", "corner_radius_mm", "fillet_radius_mm"))
    return (bounds[0] >= width - corner - radius - 1e-8 and bounds[1] >= height - corner - radius - 1e-8
            and bounds[2] >= depth - radius - 1e-8)


def Readout(row, requested, expected):
    geometry = Geometry(requested)
    witness = row["boundary"]
    angle = witness["exit_angle_deg"]
    if (type(angle) not in (int, float) or not isfinite(angle) or abs(angle - geometry["exit_angle_deg"]) > 1e-5
            or type(witness["entry_angle_deg"]) not in (int, float) or witness["entry_angle_deg"] != 0 or witness["mode"] != "sharp_exit"):
        raise ValueError("measured tangent boundary junction differs from the requested control")
    faces = row["surface_witnesses"]
    continuation = sum(BoundaryCylinder(face.get("cylinder_m"), requested, geometry) for face in faces)
    corner = sum(face["kind"] in ("torus", "corner-torus") and CornerBounds(face["bounds_m"], requested) for face in faces)
    if continuation != row["continuation_blends"] or corner != row["corner_tori"]:
        raise ValueError("sharp-exit native witness tally changed")
    if expected is None and (corner or continuation):
        raise ValueError("sharp-exit seed has an unexpected blend")
    return dict(corner_tori=corner, exit_angle_deg=angle)


def Contrast(seed, off, on):
    seed_loss = seed["volume_mm3"] - off["volume_mm3"]
    extra_loss = off["volume_mm3"] - on["volume_mm3"]
    entered_arc = (off["authored_blends"] > 0 and on["authored_blends"] > 0
                   and off["continuation_blends"] == 0 and off["corner_tori"] == 0 and on["corner_tori"] > 0
                   and seed_loss > 1e-5 and extra_loss > 1e-5)
    outcome = ("stop_at_sharp_exit" if on["continuation_blends"] == 0 else "continue_after_tangent_entry") if entered_arc else None
    return dict(seed_to_off_volume_mm3=seed_loss, off_to_on_volume_mm3=extra_loss,
                exit_angle_deg=seed["exit_angle_deg"], entered_smooth_arc=entered_arc,
                continued_past_sharp_exit=None if outcome is None else on["continuation_blends"] > 0,
                surviving_predictions=list(CANDIDATES) if outcome is None else [outcome], distinguished=outcome is not None)
