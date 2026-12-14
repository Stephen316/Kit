from math import isfinite

from Investigator.NativeDepth import primary_depth


FIELDS = {
    ("family:fillet:constant-radius-fillet", "radius_mm"): ("Fillet", "fillet", "radius_m", 1000),
    ("family:chamfer:angle-distance-chamfer", "distance_mm"): ("Chamfer", "chamfer", "distance1_m", 1000),
    ("family:bodytransform:scale", "factor"): ("Scale", "scale_body", "factor", 1),
    ("family:bodytransform:move-bodies", "dx_mm"): ("MoveCopyBody", "move_body", "translation_m", 1000),
}


def native_scalar(observed, feature, quantity):
    if quantity == "depth_mm":
        value = primary_depth(observed)
        return value * 1000 if value is not None else None
    field = FIELDS.get((feature, quantity))
    if field is None:
        return None
    kind, operation, name, scale = field
    matches = [node for node in observed.get("feature_tree", [])
               if node.get("type") == kind and isinstance(node.get("operation"), dict)
               and node["operation"].get("kind") == operation]
    if len(matches) != 1:
        return None
    value = matches[0]["operation"].get(name)
    if name == "translation_m":
        if not isinstance(value, list) or len(value) != 3 or any(type(item) not in (int, float) or not isfinite(item) for item in value):
            return None
        value = value[0]
    if type(value) not in (int, float) or not isfinite(value):
        return None
    return value * scale
