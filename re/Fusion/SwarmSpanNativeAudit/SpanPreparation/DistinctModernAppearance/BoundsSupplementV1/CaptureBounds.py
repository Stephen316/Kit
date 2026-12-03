"""Opt-in native Fusion bounding-box observations for circular span research."""

from math import isfinite


SCHEMA = "fusion-circular-span-body-bounds-v1"
CAP_CARRIERS = ("planar_face_origins", "rim_curve_centers", "seam_vertex_positions")
AXES = ("x", "y", "z")


def _read_point(point):
    values = tuple(getattr(point, axis) for axis in AXES)
    if any(type(value) is not float or not isfinite(value) for value in values):
        raise ValueError("Expected finite binary64 native point coordinates")
    return [value.hex() for value in values]


def _read_box(body, property_name):
    try:
        box = getattr(body, property_name)
        points = {
            "min_cm_hex": _read_point(box.minPoint),
            "max_cm_hex": _read_point(box.maxPoint),
        }
    except Exception as error:
        return {"status": "error", "error_type": type(error).__name__, "message": str(error)}
    return {"status": "captured", **points}


def _copy_cap_carriers(cap_cm):
    result = {}
    for carrier in CAP_CARRIERS:
        values = cap_cm[carrier]
        if (
            type(values) is not list
            or len(values) != 2
            or any(
                type(value) is not str
                or not isfinite(float.fromhex(value))
                or float.fromhex(value).hex() != value
                for value in values
            )
        ):
            raise ValueError(f"Expected two original finite hex cap coordinates for {carrier}")
        result[carrier] = values.copy()
    return result


def capture_bounds(body, cap_cm):
    """Call after the existing body and literal-cap observations in the same model state."""
    return {
        "schema": SCHEMA,
        "boundingBox": _read_box(body, "boundingBox"),
        "preciseBoundingBox": _read_box(body, "preciseBoundingBox"),
        "cap_cm_hex": _copy_cap_carriers(cap_cm),
    }
