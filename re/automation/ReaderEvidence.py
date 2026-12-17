from collections import Counter, defaultdict
import math
import re


def root_sketch_rows(document):
    if not isinstance(document, dict) or document.get("$type") != "CadDocument":
        return [], []
    source = document.get("source")
    if (
        not isinstance(source, dict)
        or source.get("$type") != "CadSource"
        or any(
            not isinstance(source.get(name), str)
            for name in ("format_id", "path", "sha256")
        )
    ):
        return [], []
    collections = {}
    for name in (
        "configurations",
        "parameters",
        "support_planes",
        "sketches",
        "selections",
        "feature_timeline",
        "bodies",
    ):
        value = document.get(name)
        if (
            not isinstance(value, dict)
            or len(value) != 1
            or "$tuple" not in value
            or not isinstance(value["$tuple"], list)
        ):
            return [], []
        collections[name] = value["$tuple"]
    if not collections["configurations"]:
        return [], []
    return collections["sketches"], collections["feature_timeline"]


def is_root_row(value, path, name, rows):
    parts = path.split("/")
    if (
        len(parts) != 4
        or parts[:3] != ["", name, "$tuple"]
        or not parts[3].isascii()
        or not parts[3].isdigit()
    ):
        return False
    index = int(parts[3])
    return index < len(rows) and rows[index] is value


def record_sketch(value, path, rows, counts, eligible):
    if not is_root_row(value, path, "sketches", rows):
        return
    identity = value.get("id")
    if not isinstance(identity, str) or not 1 <= len(identity) <= 512:
        return
    counts[identity] += 1
    entities = value.get("entities")
    if (
        isinstance(value.get("name"), str)
        and isinstance(value.get("support_plane_id"), str)
        and isinstance(entities, dict)
        and len(entities) == 1
        and "$tuple" in entities
        and isinstance(entities["$tuple"], list)
    ):
        eligible.add(identity)


def is_sketch_reference(value, path, sketches, steps):
    if not is_root_row(value, path, "feature_timeline", steps):
        return False
    kind = value.get("kind")
    reference = kind == "reference" or (
        isinstance(kind, dict)
        and len(kind) == 2
        and "$enum" in kind
        and "value" in kind
        and kind["$enum"] == "FeatureKind"
        and kind["value"] == "reference"
    )
    target = value.get("sketch_id")
    return (
        reference
        and "operation" in value
        and value["operation"] is None
        and "definition" in value
        and value["definition"] is None
        and isinstance(target, str)
        and sketches.get(target) == 1
    )


def reader_evidence(document, *, limit=200000, native_evidence=None):
    if type(limit) is not int or not 1 <= limit <= 20000000:
        raise ValueError("reader evidence limit must be between 1 and 20000000 entries")
    sketch_rows, steps = root_sketch_rows(document)
    sketch_counts, eligible_sketches = Counter(), set()
    missing_definitions = []
    records = []
    unresolved = []
    fields = []
    stack = [(document, "", None)]
    while stack:
        value, path, provenance = stack.pop()
        if len(records) + len(fields) + len(unresolved) + len(stack) > limit:
            raise ValueError(f"reader evidence exceeds {limit} entries")
        if isinstance(value, dict):
            provenance = value.get("provenance") or provenance
            kind = value.get("$type")
            if kind == "Sketch":
                record_sketch(
                    value, path, sketch_rows, sketch_counts, eligible_sketches
                )
            if kind:
                status = "typed_unverified"
                missing = None
                if kind in {"NativeFeatureDefinition", "NativeGeometry"}:
                    status = "native_only"
                    unresolved.append({"path": path, "reason": "native_only_record"})
                if kind == "FeatureStep" and value.get("definition") is None:
                    status = "partially_interpreted"
                    missing = {
                        "path": path + "/definition",
                        "reason": "missing_feature_definition",
                    }
                    unresolved.append(missing)
                records.append(
                    {
                        "path": path,
                        "type": kind,
                        "id": value.get("id"),
                        "status": status,
                        "provenance": provenance,
                        "span_scope": (
                            "enclosing_record_only" if provenance else "unavailable"
                        ),
                    }
                )
                if missing is not None:
                    missing_definitions.append((value, path, records[-1], missing))
                if kind in {"ExtrusionFeature", "RevolutionFeature"}:
                    unresolved.append(
                        {
                            "path": path,
                            "reason": "direction_frame_operation_require_independent_evidence",
                        }
                    )
                if kind == "Parameter":
                    attributes = value.get("attributes", {})
                    if attributes.get("unresolved_inch_dimension") is True:
                        unresolved.append(
                            {
                                "path": path + "/value",
                                "reason": "unresolved_inch_dimension",
                                "display": attributes.get("source_text"),
                            }
                        )
                    if "unresolved_equation_references" in attributes:
                        references = attributes["unresolved_equation_references"]
                        unresolved.append(
                            {
                                "path": path + "/expression",
                                "reason": "unresolved_equation_reference",
                                "references": references["$tuple"],
                            }
                        )
                if kind == "CadDocument":
                    target_key = "solidworks.unresolvedEquationReferences"
                    metadata = value.get("metadata", {})
                    targets = (
                        metadata.get(target_key, {})
                        if isinstance(metadata, dict)
                        else {}
                    )
                    if isinstance(targets, dict):
                        for index, target in enumerate(targets.get("$tuple", ())):
                            unresolved.append(
                                {
                                    "path": f"{path}/metadata/{target_key}/$tuple/{index}",
                                    "reason": "unresolved_equation_target",
                                    "target": target,
                                }
                            )
                if kind == "Diagnostic":
                    unresolved.append(
                        {
                            "path": path,
                            "reason": "reader_diagnostic",
                            "diagnostic": value,
                        }
                    )
            if "$bytes" in value:
                unresolved.append(
                    {
                        "path": path,
                        "reason": "retained_bytes_are_not_portable_semantics",
                    }
                )
                continue
            for key, child in reversed(sorted(value.items())):
                if key == "provenance":
                    continue
                pointer = key.replace("~", "~0").replace("/", "~1")
                stack.append((child, path + "/" + pointer, provenance))
        elif isinstance(value, list):
            stack.extend(
                (child, path + "/" + str(index), provenance)
                for index, child in reversed(list(enumerate(value)))
            )
        else:
            fields.append(
                {"path": path, "status": "reader_observation", "provenance": provenance}
            )
            if isinstance(value, str) and value.startswith("native:"):
                unresolved.append(
                    {
                        "path": path,
                        "reason": "uninterpreted_native_code",
                        "value": value,
                    }
                )
    sketches = {identity: sketch_counts[identity] for identity in eligible_sketches}
    recognized = set()
    for value, path, record, missing in missing_definitions:
        if is_sketch_reference(value, path, sketches, steps):
            record["status"] = "typed_unverified"
            recognized.add(id(missing))
    recognized.update(resolved_radial_operands(document, sketch_rows, steps, unresolved))
    unresolved = [issue for issue in unresolved if id(issue) not in recognized]
    native = None
    if native_evidence is not None:
        from NativeSourceEvidence import native_source_evidence

        native = native_source_evidence(document, native_evidence)
        for comparison in native["comparisons"]:
            if comparison["status"] != "matched":
                unresolved.append(
                    {
                        "path": comparison["path"],
                        "reason": "native_source_comparison_" + comparison["status"],
                    }
                )
        unresolved.append(
            {
                "path": "",
                "reason": "complete_source_inventory_comparison_not_established",
            }
        )
        if not native["independent"]:
            unresolved.append(
                {"path": "", "reason": "independent_source_inventory_unavailable"}
            )
        unresolved.append({"path": "", "reason": "native_acceptance_unavailable"})
    else:
        unresolved.append(
            {
                "path": "",
                "reason": "independent_source_inventory_and_native_acceptance_unavailable",
            }
        )
    return {
        "native_source_evidence": native,
        "records": records,
        "fields": fields,
        "unresolved": unresolved,
        "semantic_qualification": "unverified",
        "byte_accounting": "unavailable",
        "portable_complete": False,
        "native_acceptance": "not_established",
        "counts": {
            "records": len(records),
            "fields": len(fields),
            "unresolved": len(unresolved),
        },
    }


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
