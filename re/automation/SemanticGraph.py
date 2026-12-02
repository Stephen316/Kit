import hashlib
import json
import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from enum import Enum
from fractions import Fraction

from interchange.Features.DistanceParam import KLengthFactors
from interchange.Features.FeatureExtrude import ExtrudeFeature
from interchange.Features.FeatureKinds import NativeFeature
from interchange.Features.FeatureStep import FeatureStep
from interchange.geometry.Models.Selection import SelectPathElem
from interchange.geometry.Models.Sketch import (
    ConstraintRef,
    Sketch,
    SketchEntity,
    SketchRelation,
)
from interchange.geometry.Models.VectorSpace import SpaceVector
from interchange.Records.RecordParameter import ParameterValue
from interchange.Core.Reflection import CanonName
from interchange.Records.RecordProvenance import Provenance, ProvenanceSpan
from interchange.serialization.Wire import ResolveField

COLLECTIONS = (
    "configurations",
    "parameters",
    "support_planes",
    "sketches",
    "selections",
    "feature_timeline",
    "bodies",
    "materials",
)
REFERENCES = {
    "ConstraintRef": {"entity_id"},
    "SketchRelation": {"parameter_id"},
    "Sketch": {"support_plane_id", "parameter_ids", "closed_profile_entity_ids"},
    "Parameter": {"owner_id"},
    "Expression": {"parameter_ids"},
    "SupportPlane": {"support_selection_id", "offset_parameter_id"},
    "SelectPathElem": {"entity_id"},
    "FeatureStep": {
        "input_feature_ids",
        "sketch_id",
        "parameter_ids",
        "selection_ids",
        "OutputBodyIds",
    },
    "Configuration": {"parent_id", "suppressed_feature_ids"},
    "ParamOverride": {"parameter_id"},
    "FeatureCfgState": {"configuration_id", "parameter_override_ids"},
    "DesignBody": {"final_feature_id", "material_id"},
    "DistanceExtrude": {
        "AlongParameterId",
        "AgainstParameterId",
        "StartOffsetId",
        "TaperParameterId",
        "SecondTaperId",
    },
    "PlaneExtrude": {
        "PlaneSelectionId",
        "OffsetParameterId",
        "LengthParameterId",
        "TaperParameterId",
    },
    "AngularRevolve": {"AxisSelectionId", "AlongParameterId", "AgainstParameterId"},
    "PlaneRevolve": {"AxisSelectionId", "PlaneSelectionIds"},
    "ExtrudeFeature": {"up_to_reference", "second_up_to_reference"},
    "RefPlaneFeature": {"support_plane_id", "reference_plane_id"},
    "FilletFeature": {"variable_radius_parameter_ids"},
    "RevolveFeature": {"axis_entity_id"},
    "LinearPattern": {"direction_selection_id"},
    "CirclePattern": {"axis_selection_id"},
    "ScopedExtrude": {"SelectedBodyIds", "AffectedBodyIds"},
    "DistanceCut": {"TargetBodyIds"},
    "FaceOffset": {"TargetBodyId", "FaceSelectionId", "DistanceParamId"},
    "BoundConstructionPlane": {
        "SupportPlaneId",
        "ScalarParameterId",
        "OffsetParameterId",
    },
    "BoundScale": {"FactorParameterIds", "CenterSelectionId", "BodySelectionIds"},
}
UNORDERED_REFERENCES = {"parameter_ids", "suppressed_feature_ids"}
LENGTH_FIELDS = {
    "PointGeometry": {"point"},
    "LineGeometry": {"start", "end"},
    "CircleGeometry": {"center", "radius"},
    "ArcGeometry": {"center", "radius"},
    "EllipseGeometry": {"center", "major_radius", "minor_radius"},
    "ArcEllipseGeom": {"center", "major_radius", "minor_radius"},
    "HyperbolaGeom": {"center", "major_radius", "minor_radius"},
    "ArcHyperGeom": {"center", "major_radius", "minor_radius"},
    "ParabolaGeom": {"center", "focal_length"},
    "ArcParabGeom": {"center", "focal_length"},
    "SplineGeometry": {"control_points"},
    "Transform": {"origin"},
    "BoundingBox": {"minimum", "maximum"},
    "Selection": {"point"},
    "MoveBodyFeature": {"translation"},
}
DIMENSIONLESS_FIELDS = {
    "Transform": {"x_axis", "y_axis", "z_axis"},
    "DistanceExtrude": {"Direction"},
    "PlaneExtrude": {"Direction"},
    "AngularRevolve": {"AxisDirection"},
    "PlaneRevolve": {"AxisDirection"},
    "ExtrudeFeature": {"direction"},
    "EllipseGeometry": {"major_axis"},
    "ArcEllipseGeom": {"major_axis"},
    "HyperbolaGeom": {"major_axis"},
    "ArcHyperGeom": {"major_axis"},
    "ParabolaGeom": {"axis"},
    "ArcParabGeom": {"axis"},
    "SplineGeometry": {"knots", "weights"},
    "MaterialRecord": {"ColorValue"},
    "ScaleFeature": {"factors"},
}
PRIMITIVE_TYPES = {
    "number": (int, float),
    "integer": (int,),
    "boolean": (bool,),
    "string": (str,),
}


def tag(value):
    return value.value if isinstance(value, Enum) else value


def pointer(value):
    return str(value).replace("~", "~0").replace("/", "~1")


def evidence_digest(value):
    from interchange.serialization.EncodeData import ToData

    encoded = json.dumps(
        ToData(value), sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    return hashlib.sha256(encoded.encode()).hexdigest()


SW_PART_FORMAT = "solidworks.sldprt"
SW_RESOLVED_STREAM = "Contents/Config-0-ResolvedFeatures"
FRONT_NORMAL = (0.0, 0.0, 1.0)


def only(records):
    values = tuple(records)
    return values[0] if len(values) == 1 else None


def source_record_span(record, native_id, record_kind, expected_attributes=None):
    proof = record.provenance
    if (
        proof is None
        or (proof.adapter, proof.native_id, proof.confidence)
        != (SW_PART_FORMAT, str(native_id), 1.0)
        or dict(proof.attributes) != (expected_attributes or {})
    ):
        return None
    span = only(item for item in proof.spans if item.record_kind == record_kind)
    if span is not None and (
        span.stream == SW_RESOLVED_STREAM
        and type(span.offset) is int
        and type(span.length) is int
        and span.offset >= 0
        and span.length > 0
    ):
        return span
    return None


def span_frame(span):
    return span.offset, span.length


def span_contains(owner, child, width):
    return (
        owner is not None
        and child is not None
        and child.length == width
        and owner.offset <= child.offset <= owner.offset + owner.length - width
    )


def unique_native_record(records, identity, native_id, sketch_id=None):
    if not identity:
        return None
    record = only(
        item
        for item in records
        if item.id == identity
        or item.attributes.get("native_object_id") == native_id
        or (item.provenance is not None and item.provenance.native_id == str(native_id))
        or (sketch_id is not None and item.sketch_id == sketch_id)
    )
    if record is None or record.id != identity:
        return None
    local_id = record.attributes.get("native_object_id")
    return record if type(local_id) is int and local_id == native_id else None


def normal_xyz(value):
    return (value.x, value.y, value.z) if isinstance(value, SpaceVector) else None


def own_sketch_axis(selections):
    hit = only(
        (index, item)
        for index, item in enumerate(selections)
        if (
            isinstance(item.query, Mapping)
            and item.query.get("topology_role") == "direction_axis"
        )
        or any(
            isinstance(element, SelectPathElem) and element.subelement == "N_Axis"
            for element in item.path
        )
    )
    if hit is None:
        return None
    index, selection = hit
    query = selection.query
    if (
        not isinstance(query, Mapping)
        or set(query) != {"topology_role", "native_owner_id", "native_target_id"}
        or query["topology_role"] != "direction_axis"
        or len(selection.path) != 1
        or selection.point is not None
        or selection.attributes
    ):
        return None
    owner_id, target_id = query["native_owner_id"], query["native_target_id"]
    if (
        type(owner_id) is not int
        or type(target_id) is not int
        or min(owner_id, target_id) <= 0
        or owner_id == target_id
    ):
        return None
    attributes = dict(selection.provenance.attributes) if selection.provenance else {}
    if attributes and (
        set(attributes) != {"native_target_name"}
        or not isinstance(attributes["native_target_name"], str)
        or not attributes["native_target_name"]
    ):
        return None
    span = source_record_span(
        selection, f"{owner_id}:axis:N_Axis", "direction-axis", attributes
    )
    if span is None or len(selection.provenance.spans) != 1:
        return None
    return index, selection, span, owner_id, target_id


def positive_blind_boss(boss):
    feature = boss.definition
    return (
        not boss.suppressed
        and tag(boss.kind) == "extrusion"
        and tag(boss.operation) in {"join", "create"}
        and type(boss.attributes.get("operation_code")) is int
        and boss.attributes["operation_code"] == 0
        and isinstance(feature, ExtrudeFeature)
        and tag(feature.end_condition) == "blind"
        and not feature.reversed
        and not feature.symmetric
        and normal_xyz(feature.direction) == FRONT_NORMAL
        and isinstance(feature.length, ParameterValue)
        and tag(feature.length.kind) == "length"
        and feature.length.unit in KLengthFactors
        and type(feature.length.value) in (float, int)
        and 0 < feature.length.value < math.inf
    )


def front_support(document, owner, sketch):
    plane = unique_native_record(document.support_planes, sketch.support_plane_id, 2)
    datum = unique_native_record(
        document.feature_timeline, only(owner.input_feature_ids), 2
    )
    if (
        plane is None
        or datum is None
        or datum.suppressed
        or datum.operation is not None
        or tag(datum.kind) != "reference"
        or datum.order >= owner.order
        or source_record_span(datum, 2, "feature-record") is None
        or source_record_span(plane, 2, "support-plane-frame") is None
        or plane.name != "Front Plane"
        or plane.attributes.get("principal") is not True
        or normal_xyz(plane.transform.z_axis) != FRONT_NORMAL
        or sketch.attributes.get("support_plane_source") != "typed-archive-reference"
        or sketch.attributes.get("support_plane_native_id") != 2
        or sketch.attributes.get("unframed_support_plane_native_id") is not None
    ):
        return None
    return plane


def direction_owner_observation(document):
    if document.source.format_id != SW_PART_FORMAT:
        return None
    evidence = own_sketch_axis(document.selections)
    boss = only(
        step for step in document.feature_timeline if step.operation is not None
    )
    if evidence is None or boss is None or not positive_blind_boss(boss):
        return None
    index, selection, span, owner_id, target_id = evidence
    if unique_native_record(document.feature_timeline, boss.id, owner_id) is not boss:
        return None
    sketch = unique_native_record(document.sketches, boss.sketch_id, target_id)
    if (
        sketch is None
        or sketch.suppressed
        or boss.attributes.get("profile_native_id") != target_id
    ):
        return None
    (element,) = selection.path
    if not isinstance(element, SelectPathElem):
        return None
    path = (element.entity_kind, element.entity_id, element.subelement)
    if not (
        path == ("native", sketch.name, "N_Axis")
        and not selection.provenance.attributes
    ) and not (
        path == ("sketch", sketch.id, "N_Axis")
        and tag(boss.operation) == "create"
        and dict(selection.provenance.attributes) == {"native_target_name": sketch.name}
    ):
        return None
    owner = unique_native_record(
        (step for step in document.feature_timeline if step is not boss),
        only(boss.input_feature_ids),
        target_id,
        sketch.id,
    )
    if (
        owner is None
        or owner.sketch_id != sketch.id
        or owner.order >= boss.order
        or owner.suppressed
        or owner.operation is not None
        or tag(owner.kind) != "reference"
        or not isinstance(owner.definition, NativeFeature)
        or owner.definition.object_data.get("native_class") != "moProfileFeature_c"
    ):
        return None
    owner_span = source_record_span(owner, target_id, "feature-record")
    sketch_span = source_record_span(sketch, target_id, "sketch-record")
    support_ref = source_record_span(sketch, target_id, "sketch-support-reference")
    boss_span = source_record_span(boss, owner_id, "feature-record")
    profile_ref = source_record_span(boss, owner_id, "operation-profile-reference")
    if (
        not span_contains(sketch_span, support_ref, 4)
        or owner_span is None
        or span_frame(owner_span) != span_frame(sketch_span)
        or not span_contains(boss_span, profile_ref, 2)
        or span_frame(span) != span_frame(boss_span)
    ):
        return None
    plane = front_support(document, owner, sketch)
    if plane is None:
        return None
    # Retained bytes bind the reader's source identity without re-reading their native records.
    metadata = document.metadata
    if not isinstance(metadata, Mapping):
        return None
    source_bytes, source_sha = (
        metadata.get("solidworks_source_bytes"),
        document.source.sha256,
    )
    if (
        metadata.get("adapter") != SW_PART_FORMAT
        or metadata.get("solidworks_source_format_id") != SW_PART_FORMAT
        or metadata.get("solidworks_source_sha256") != source_sha
        or not isinstance(source_bytes, bytes)
        or not source_bytes
        or hashlib.sha256(source_bytes).hexdigest() != source_sha
    ):
        return None
    return {
        "classification": "reader_reported_native_direction_owner",
        "path": f"/selections/{index}",
        "source_sha256": source_sha,
        "selection_id": selection.id,
        "operation_id": boss.id,
        "sketch_owner_id": owner.id,
        "sketch_id": sketch.id,
        "support_plane_id": plane.id,
        "provenance_span": {
            "stream": span.stream,
            "offset": span.offset,
            "length": span.length,
            "record_kind": span.record_kind,
        },
    }
def matching_record_span(owner, sketch):
    definition = owner.definition
    if (
        not isinstance(definition, NativeFeature)
        or definition.format_id != "solidworks.sldprt"
    ):
        return None
    data = definition.object_data
    if not isinstance(data, Mapping) or data.get("native_class") != "moProfileFeature_c":
        return None
    native_id = data.get("native_object_id")
    if type(native_id) is not int:
        return None

    locations = []
    for provenance, kind in (
        (owner.provenance, "feature-record"),
        (sketch.provenance, "sketch-record"),
    ):
        if (
            not isinstance(provenance, Provenance)
            or provenance.adapter != definition.format_id
            or provenance.native_id != str(native_id)
            or not isinstance(provenance.spans, tuple)
        ):
            return None
        spans = [
            span
            for span in provenance.spans
            if isinstance(span, ProvenanceSpan) and span.record_kind == kind
        ]
        if len(spans) != 1:
            return None
        (span,) = spans
        if (
            not isinstance(span.stream, str)
            or not span.stream
            or span.stream != data.get("native_stream")
            or type(span.offset) is not int
            or span.offset < 0
            or type(span.length) is not int
            or span.length <= 0
        ):
            return None
        locations.append((span.stream, span.offset, span.length))
    if locations[0] != locations[1]:
        return None
    stream, offset, length = locations[0]
    return {"stream": stream, "offset": offset, "length": length}


def native_sketch_observations(document, sketch_ids):
    if document.source.format_id != "solidworks.sldprt" or not isinstance(
        document.feature_timeline, tuple
    ):
        return
    owners = [
        (index, step)
        for index, step in enumerate(document.feature_timeline)
        if isinstance(step, FeatureStep)
        and tag(step.kind) == "reference"
        and step.operation is None
        and isinstance(step.sketch_id, str)
        and sketch_ids.get(step.sketch_id) == 1
    ]
    owner_counts = Counter(step.sketch_id for _, step in owners)
    sketches = {
        sketch.id: sketch for sketch in document.sketches if isinstance(sketch, Sketch)
    }
    for index, owner in owners:
        sketch = sketches[owner.sketch_id]
        if (
            owner_counts[sketch.id] != 1
            or owner.suppressed
            or sketch.suppressed
            or not isinstance(sketch.constraints, tuple)
        ):
            continue
        span = matching_record_span(owner, sketch)
        if span is None:
            continue
        constraints = []
        for relation in sketch.constraints:
            if (
                not isinstance(relation, SketchRelation)
                or not isinstance(relation.references, tuple)
                or not all(isinstance(ref, ConstraintRef) for ref in relation.references)
            ):
                break
            constraints.append(
                {
                    "constraint_id": relation.id,
                    "kind": tag(relation.kind),
                    "parameter_id": relation.parameter_id,
                    "references": [
                        {"entity_id": ref.entity_id, "point": ref.point}
                        for ref in relation.references
                    ],
                }
            )
        else:
            yield {
                "path": f"/feature_timeline/{index}/sketch_id",
                "classification": "reader_reported_native_sketch_owner",
                "owner_id": owner.id,
                "sketch_id": sketch.id,
                "source_span": span,
                "constraints": constraints,
            }


def build_graph(document, geometry_unit, *, max_nodes=4096, max_fields=100000):
    if geometry_unit not in KLengthFactors:
        raise ValueError("geometry unit must explicitly select mm, cm, m, in or ft")
    if type(max_nodes) is not int or not 1 <= max_nodes <= 20000:
        raise ValueError("node limit must be an integer from 1 through 20000")
    if type(max_fields) is not int or not 1 <= max_fields <= 200000:
        raise ValueError("field limit must be an integer from 1 through 200000")
    factor = Fraction(str(KLengthFactors[geometry_unit]))
    if len(document.sketches) > max_nodes:
        raise ValueError("semantic sketch inventory exceeds its node limit")
    sketch_ids = (
        Counter(value.id for value in document.sketches if isinstance(value, Sketch))
        if isinstance(document.sketches, tuple)
        else Counter()
    )
    graph = {
        "nodes": {},
        "issues": [],
        "observations": [],
        "geometry_unit": geometry_unit,
    }
    count = 0

    def issue(path, reason, value=None):
        item = {"path": path, "reason": reason}
        if value is not None:
            item["evidence_sha256"] = evidence_digest(value)
        graph["issues"].append(item)

    def atom(node, path, value, quantity="exact", scale=1.0):
        nonlocal count
        count += 1
        if count > max_fields:
            raise ValueError("semantic graph exceeds its field limit")
        value = tag(value)
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("semantic graph contains a nonfinite number")
        if isinstance(value, str) and len(value) > 65536:
            raise ValueError("semantic field text exceeds 65536 characters")
        if (
            quantity != "exact"
            and value is not None
            and type(value) not in (int, float)
        ):
            raise ValueError("semantic quantities require numeric magnitudes")
        if type(value) in (int, float) and quantity != "exact":
            ratio = Fraction(str(value)) * Fraction(str(scale))
            value = (
                ratio.numerator
                if type(value) is int and ratio.denominator == 1
                else float(ratio)
            )
            if not math.isfinite(value):
                raise ValueError("normalized semantic quantity is nonfinite")
        node["fields"][path] = {"value": value, "quantity": quantity}
        if type(value) in (int, float) and quantity != "exact":
            node["fields"][path]["exact_ratio"] = [
                str(ratio.numerator),
                str(ratio.denominator),
            ]

    def reference(node, role, value, ordered=True):
        if value is None or value == "":
            atom(node, role, value)
            return
        if isinstance(value, str):
            if len(value) > 512:
                raise ValueError("semantic reference exceeds 512 characters")
            node["links"].append({"role": role, "target": value})
            return
        if not isinstance(value, (tuple, list)):
            raise ValueError("semantic reference must be an identity or collection")
        atom(node, role + "/count", len(value))
        for index, child in enumerate(value):
            reference(node, role + (f"/{index}" if ordered else "/member"), child)

    def walk(node, value, path, quantity="exact", scale=1.0, depth=0):
        if depth > 48:
            raise ValueError("semantic graph exceeds its nesting limit")
        if isinstance(value, Enum):
            atom(node, path, value.value)
            if value.value == "native":
                issue(node["path"] + path, "uninterpreted_native_value", value)
            return
        if value is None or type(value) in (str, bool, int, float):
            atom(node, path, value, quantity, scale)
            if isinstance(value, str) and (
                value == "native" or value.startswith("native:")
            ):
                issue(node["path"] + path, "uninterpreted_native_value", value)
            return
        if isinstance(value, bytes):
            atom(node, path + "/size_bytes", len(value))
            atom(node, path + "/sha256", hashlib.sha256(value).hexdigest())
            issue(node["path"] + path, "retained_bytes_are_not_portable_semantics")
            return
        if isinstance(value, Mapping):
            atom(node, path + "/count", len(value))
            for key in sorted(value):
                if not isinstance(key, str):
                    raise ValueError("semantic mapping requires text keys")
                walk(node, value[key], path + "/" + pointer(key), depth=depth + 1)
            return
        if isinstance(value, (tuple, list, set, frozenset)):
            children = (
                sorted(value, key=lambda item: str(tag(item)))
                if isinstance(value, (set, frozenset))
                else value
            )
            atom(node, path + "/count", len(children))
            for index, child in enumerate(children):
                walk(node, child, path + f"/{index}", quantity, scale, depth + 1)
            return
        if not is_dataclass(value):
            raise ValueError("semantic graph contains an unsupported record")
        kind = CanonName(type(value))
        atom(node, path + "/record_type", kind)
        if kind in {"NativeGeometry", "NativeFeature", "NativeFeatureDefinition"}:
            issue(node["path"] + path, "native_only_record")
        if kind == "Expression" and value.language != "kit":
            issue(
                node["path"] + path, "uninterpreted_expression_language", value.language
            )
        if kind == "ParameterValue":
            category, unit = tag(value.kind), value.unit
            expected = (
                PRIMITIVE_TYPES.get(category) if isinstance(category, str) else None
            )
            if expected is not None and type(value.value) not in expected:
                issue(node["path"] + path, "invalid_parameter_value_domain", value)
                graph["issues"][-1]["observation"] = {
                    "declared_kind": category,
                    "value": value.value,
                    "value_type": type(value.value).__name__,
                    "unit": unit,
                }
            elif not isinstance(category, str) or category not in {
                *PRIMITIVE_TYPES,
                "length",
                "angle",
                "quantity",
            }:
                issue(node["path"] + path, "unsupported_parameter_value_kind", value)
            if category in {"length", "angle"} and type(value.value) not in (
                int,
                float,
            ):
                raise ValueError("dimensional parameters require numeric magnitudes")
            if category == "length" and unit in KLengthFactors:
                atom(node, path + "/kind", category)
                atom(
                    node,
                    path + "/value",
                    value.value,
                    "length_mm",
                    KLengthFactors[unit],
                )
                graph["observations"].append(
                    {"path": node["path"] + path, "original_unit": unit}
                )
                return
            if category == "angle" and unit in {"rad", "deg"}:
                atom(node, path + "/kind", category)
                atom(
                    node,
                    path + "/value",
                    value.value,
                    "angle_rad",
                    1.0 if unit == "rad" else math.pi / 180,
                )
                graph["observations"].append(
                    {"path": node["path"] + path, "original_unit": unit}
                )
                return
            if category == "number" and not unit and type(value.value) in (int, float):
                atom(node, path + "/kind", category)
                atom(node, path + "/value", value.value, "dimensionless")
                return
            if category in {"length", "angle", "quantity"} or unit:
                issue(node["path"] + path, "unsupported_parameter_quantity", value)
        for field in fields(value):
            name = ResolveField(type(value), field.name)
            child = getattr(value, name)
            location = path + "/" + pointer(name)
            if kind == "FeatureStep" and name == "definition" and child is None:
                if (
                    isinstance(value, FeatureStep)
                    and isinstance(document.feature_timeline, tuple)
                    and path == ""
                    and node["path"].startswith("/feature_timeline/")
                    and tag(value.kind) == "reference"
                    and value.operation is None
                    and isinstance(value.sketch_id, str)
                    and sketch_ids.get(value.sketch_id) == 1
                ):
                    graph["observations"].append(
                        {
                            "path": node["path"] + location,
                            "classification": "declared_sketch_reference",
                            "sketch_id": value.sketch_id,
                        }
                    )
                else:
                    issue(node["path"] + location, "missing_feature_definition")
            if name in {"id", "EntityId", "provenance"} or (
                name in {"name", "EntityName"} and kind != "MaterialRecord"
            ):
                graph["observations"].append(
                    {
                        "path": node["path"] + location,
                        "evidence_sha256": evidence_digest(child),
                    }
                )
                if name == "provenance" and child is not None:
                    if child.attributes:
                        issue(
                            node["path"] + location + "/attributes",
                            "unclassified_native_or_extension_fields",
                            child.attributes,
                        )
                    if child.confidence != 1.0:
                        issue(
                            node["path"] + location + "/confidence",
                            "unverified_source_confidence",
                            child.confidence,
                        )
                continue
            if name in {"attributes", "metadata"}:
                if child:
                    issue(
                        node["path"] + location,
                        "unclassified_native_or_extension_fields",
                        child,
                    )
                continue
            if name in REFERENCES.get(kind, set()):
                reference(node, location, child, name not in UNORDERED_REFERENCES)
                continue
            if child and (
                name.endswith(("_id", "_ids", "Id", "Ids"))
                or (kind == "Selection" and name == "query")
            ):
                issue(
                    node["path"] + location, "unclassified_reference_semantics", child
                )
            if kind == "Sketch" and name in {"entities", "constraints"}:
                atom(node, location + "/count", len(child))
                continue
            child_quantity, child_scale = quantity, scale
            if name in LENGTH_FIELDS.get(kind, set()):
                child_quantity, child_scale = "length_mm", factor
            elif name in DIMENSIONLESS_FIELDS.get(kind, set()):
                child_quantity, child_scale = "dimensionless", 1.0
            elif kind in {"AngularRevolve", "PlaneRevolve"} and name == "AxisOrigin":
                child_quantity, child_scale = "length_mm", 1.0
            elif kind == "TopologyCounts" and name == "volume":
                child_quantity, child_scale = "volume_mm3", factor**3
            elif kind == "TopologyCounts" and name == "surface_area":
                child_quantity, child_scale = "area_mm2", factor**2
            elif name in {"start_angle", "end_angle"} and kind in {
                "ArcGeometry",
                "ArcEllipseGeom",
                "ArcHyperGeom",
                "ArcParabGeom",
            }:
                child_quantity, child_scale = "angle_rad", 1.0
            elif kind == "PlaneRevolve" and name in {"StartRadians", "EndRadians"}:
                child_quantity, child_scale = "angle_rad", 1.0
            walk(node, child, location, child_quantity, child_scale, depth + 1)

    def add(value, path, owner, role):
        identity = value.id
        if not isinstance(identity, str) or not identity or len(identity) > 512:
            raise ValueError("semantic node requires a bounded nonempty identity")
        if identity in graph["nodes"] or len(graph["nodes"]) >= max_nodes:
            raise ValueError(
                "semantic node identity is duplicated or exceeds its limit"
            )
        kind = CanonName(type(value))
        if hasattr(value, "kind"):
            kind += ":" + str(tag(value.kind))
        label = value.name if hasattr(value, "name") else None
        if label is not None and (not isinstance(label, str) or len(label) > 65536):
            raise ValueError("semantic label exceeds its text limit")
        node = {"kind": kind, "fields": {}, "links": [], "path": path, "label": label}
        graph["nodes"][identity] = node
        graph["nodes"][owner]["links"].append({"role": role, "target": identity})
        node["links"].append({"role": "owned_by", "target": owner})
        walk(node, value, "")
        if CanonName(type(value)) == "Sketch":
            for collection in ("entities", "constraints"):
                for index, child in enumerate(getattr(value, collection)):
                    add(child, path + f"/{collection}/{index}", identity, collection)
            entity_ids = {
                entity.id
                for entity in value.entities
                if isinstance(entity, SketchEntity)
            }
            for link in node["links"]:
                if (
                    link["role"].startswith("/closed_profile_entity_ids/")
                    and link["target"] not in entity_ids
                ):
                    issue(
                        path + link["role"],
                        "profile_member_outside_sketch",
                        link["target"],
                    )

    root = {"kind": "CadDocument", "fields": {}, "links": [], "path": ""}
    graph["nodes"]["@document"] = root
    if document.source.attributes:
        issue(
            "/source/attributes",
            "unclassified_native_or_extension_fields",
            document.source.attributes,
        )
    atom(root, "/schema_version", document.schema_version)
    walk(root, document.capabilities, "/capabilities")
    graph["observations"].append(
        {"path": "/units", "original_unit": tag(document.units)}
    )
    for collection in COLLECTIONS:
        records = getattr(document, collection)
        atom(root, "/" + collection + "/count", len(records))
        for index, value in enumerate(records):
            add(value, f"/{collection}/{index}", "@document", collection)
    graph["observations"].extend(native_sketch_observations(document, sketch_ids))
    for name in (
        "assembly",
        "brep",
        "brep_payloads",
        "meshes",
        "diagnostics",
        "metadata",
    ):
        value = getattr(document, name)
        if value:
            issue("/" + name, "domain_requires_independent_comparison", value)
    for identity, node in graph["nodes"].items():
        for link in node["links"]:
            if link["target"] not in graph["nodes"]:
                issue(
                    node["path"] + link["role"], "unresolved_reference", link["target"]
                )
    graph["field_count"] = count
    direction_owner = direction_owner_observation(document)
    if direction_owner is not None:
        graph["observations"].append(direction_owner)
    return graph
