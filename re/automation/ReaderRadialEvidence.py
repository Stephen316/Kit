from collections import defaultdict
import math
import re


RADIAL_PATH = re.compile(
    r"/sketches/\$tuple/([0-9]+)/constraints/\$tuple/([0-9]+)/attributes/native_references/\$tuple/0"
)


def map_row(value):
    return value if isinstance(value, dict) else {}


def tuple_rows(value):
    rows = map_row(value).get("$tuple")
    return rows if isinstance(rows, list) else []


def row_value(value, name):
    return map_row(value).get(name)


def keyed(rows, name):
    result = defaultdict(list)
    for row in rows:
        key = row_value(row, name)
        if isinstance(key, str):
            result[key].append(row)
    return result


def near(value, expected):
    if type(value) not in (float, int) or type(expected) not in (float, int):
        return False
    try:
        return math.isfinite(value) and math.isfinite(expected) and math.isclose(
            value, expected, rel_tol=1e-9, abs_tol=1e-9
        )
    except OverflowError:
        return False


def provenance_span(row, role, owner):
    provenance = map_row(row.get("provenance"))
    spans = tuple_rows(provenance.get("spans"))
    native_id = provenance.get("native_id")
    if (
        provenance.get("adapter") == "solidworks.sldprt"
        and isinstance(native_id, str)
        and native_id.startswith(owner + ":")
        and len(spans) == 1
        and row_value(spans[0], "record_kind") == role
        and type(row_value(spans[0], "offset")) is int
        and isinstance(row_value(spans[0], "stream"), str)
    ):
        return spans[0]
    return {}


def validated_radial(sketch, constraint, parameters, owners):
    sketch_id = sketch.get("id")
    owner_match = re.fullmatch(r"sldprt:sketch:([0-9]+)", sketch_id) if isinstance(sketch_id, str) else None
    if not owner_match:
        return False
    owner = owner_match[1]
    feature_id = "sldprt:feature:" + owner
    linked = owners.get(feature_id, ())
    if len(linked) != 1 or linked[0].get("sketch_id") != sketch_id:
        return False
    attributes = map_row(constraint.get("attributes"))
    ref = tuple_rows(constraint.get("references"))
    parameter_id = constraint.get("parameter_id")
    if (
        constraint.get("$type") != "SketchConstraint"
        or constraint.get("kind") != "diameter"
        or constraint.get("suppressed") is not False
        or constraint.get("driving") is not True
        or tuple_rows(attributes.get("native_references")) != ["native:8136:0"]
        or len(ref) != 1
        or row_value(ref[0], "$type") != "ConstraintReference"
        or row_value(ref[0], "point") != ""
        or not isinstance(parameter_id, str)
        or len(parameters.get(parameter_id, ())) != 1
    ):
        return False
    parameter = parameters[parameter_id][0]
    parameter_attrs = map_row(parameter.get("attributes"))
    operands = tuple_rows(parameter_attrs.get("native_operands"))
    value = map_row(parameter.get("value"))
    constraint_span = provenance_span(constraint, "sketch-constraint", owner)
    parameter_span = provenance_span(parameter, "dimension-scalar", owner)
    if (
        parameter.get("$type") != "Parameter"
        or parameter.get("owner_id") != feature_id
        or parameter_attrs.get("native_role") != "driving"
        or parameter_attrs.get("native_unit") != "m"
        or parameter_attrs.get("dimension_kind") != "diameter"
        or len(operands) != 1
        or type(row_value(operands[0], "entity_index")) is not int
        or operands[0]["entity_index"] != 0
        or type(row_value(operands[0], "kind_code")) is not int
        or operands[0]["kind_code"] != 0x8136
        or type(row_value(operands[0], "offset")) is not int
        or not constraint_span
        or not parameter_span
        or parameter_span["offset"] != constraint_span["offset"]
        or parameter_span["stream"] != constraint_span["stream"]
        or operands[0]["offset"] <= parameter_span["offset"]
        or value.get("unit") != "mm"
        or not near(value.get("value"), attributes.get("native_value"))
    ):
        return False
    native_value = parameter_attrs.get("native_value")
    if type(native_value) not in (int, float) or native_value <= 0 or not near(value.get("value"), native_value * 1000):
        return False
    circles = [
        entity for entity in tuple_rows(sketch.get("entities"))
        if row_value(row_value(entity, "geometry"), "$type") == "CircleGeometry"
    ]
    matching_diameters = [
        entity for entity in circles
        if type(row_value(entity["geometry"], "radius")) in (int, float)
        and near(entity["geometry"]["radius"] * 2, value.get("value"))
    ]
    indexed = [
        entity for entity in circles
        if type(row_value(row_value(entity, "attributes"), "object_index")) is int
        and entity["attributes"]["object_index"] == 1
    ]
    if len(indexed) != 1 or len(matching_diameters) != 1 or indexed[0] is not matching_diameters[0]:
        return False
    entity = indexed[0]
    entity_span = provenance_span(entity, "sketch-native-marker", owner)
    return (
        entity.get("id") == row_value(ref[0], "entity_id")
        and bool(entity_span)
        and entity["id"] == sketch_id + ":native:" + str(entity_span["offset"])
        and entity_span["stream"] == parameter_span["stream"]
    )


def resolved_radial_operands(document, sketches, steps, issues):
    if not sketches or row_value(document.get("source"), "format_id") != "solidworks.sldprt":
        return set()
    candidates = [
        (issue, RADIAL_PATH.fullmatch(issue["path"])) for issue in issues
        if issue.get("reason") == "uninterpreted_native_code" and issue.get("value") == "native:8136:0"
    ]
    if not candidates:
        return set()
    parameters = keyed(tuple_rows(document.get("parameters")), "id")
    owners = keyed(steps, "id")
    sketch_ids = keyed(sketches, "id")
    result = set()
    for issue, match in candidates:
        if not match:
            continue
        sketch_index, constraint_index = map(int, match.groups())
        sketch = map_row(sketches[sketch_index])
        identity = sketch.get("id")
        if not isinstance(identity, str) or len(sketch_ids[identity]) != 1:
            continue
        constraint = map_row(tuple_rows(sketch.get("constraints"))[constraint_index])
        if validated_radial(sketch, constraint, parameters, owners):
            result.add(id(issue))
    return result
