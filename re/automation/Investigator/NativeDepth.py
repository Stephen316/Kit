from math import isfinite


def primary_depth(observed):
    values = []
    for node in observed.get("feature_tree", []):
        operation = node.get("operation") or {}
        value = None
        if operation.get("kind") == "extrude" and operation.get("end1") in (0, 6):
            value = operation.get("depth1_m")
        elif (node.get("type") == "Extrusion" and operation.get("end_condition") == 0
              and operation.get("both_directions") is False):
            value = operation.get("depth_m")
        if value is not None:
            if type(value) not in (int, float) or not isfinite(value):
                return None
            values.append(value)
    return values[0] if len(values) == 1 else None
