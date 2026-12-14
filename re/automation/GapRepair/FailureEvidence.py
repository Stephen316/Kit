import re
from math import isfinite

from CatalogueReplay import json_bytes


MISSING = object()
REQUIREMENTS = {
    "native_only_record": "typed_portable_record",
    "missing_feature_definition": "typed_feature_definition",
    "retained_bytes_are_not_portable_semantics": "interpreted_portable_fields",
    "uninterpreted_native_code": "interpreted_enum_value",
    "reader_refusal": "decoded_document",
    "reader_diagnostic": "reader_diagnostic_resolved",
    "unresolved_equation_reference": "resolved_equation_reference",
    "unresolved_equation_target": "resolved_equation_target",
}


def value_at(document, path):
    value = document
    for token in path.split("/")[1:]:
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            value = value.get(token, MISSING)
        elif isinstance(value, list) and token.isascii() and token.isdecimal() and len(token) < 10:
            index = int(token)
            value = value[index] if index < len(value) else MISSING
        else:
            return MISSING
    return value


def reader_value(value):
    if value is MISSING:
        return {"kind": "absent", "value": None}
    if isinstance(value, dict):
        if "$bytes" in value and isinstance(value["$bytes"], str):
            return {"kind": "retained_bytes", "value": {"base64_characters": len(value["$bytes"])}}
        if "$type" in value:
            actual = {"kind": "record_type", "value": value["$type"]}
            if value["$type"] == "Diagnostic":
                actual["diagnostic"] = {key: value[key] for key in ("code", "severity", "message")
                                        if key in value}
            if value["$type"] in {"NativeFeatureDefinition", "NativeGeometry"}:
                data = value.get("object_data") or value.get("data") or {}
                actual["native_type"] = {key: item for record in (value, data) for key, item in record.items()
                                         if key in {"type_id", "native_class", "xml_tag", "entity_type", "native_kind"}
                                         and isinstance(item, (str, int))}
            return actual
        if set(value) == {"$enum", "value"}:
            return {"kind": "enum", "value": value}
        return {"kind": "object", "value": None}
    if isinstance(value, list):
        return {"kind": "list", "value": len(value)}
    return {"kind": "reader_value", "value": value}


def failure_details(result, document, rule, paths):
    native = result.get("native_source_evidence") or {}
    comparisons = {row["path"]: row for row in native.get("comparisons", [])}
    binding = {key: native[key] for key in ("capture_result_sha256", "report_sha256",
                "bundle_sha256", "verification_mode", "independent") if key in native}
    reason = rule["reason"]
    unresolved = {(row["path"], row["reason"]) for row in result.get("unresolved", [])}
    rows = []
    for path in sorted(set(paths)):
        row = comparisons.get(path)
        value = value_at(document, path)
        detail = {"path": path, "reason": reason, "source_basis": binding}
        if row and row["scope"] == "primary_extrusion_depth_only":
            detail.update(
                expected={"kind": "measurement", "value": row["native_mm"], "unit": "mm"},
                actual={"kind": "measurement", "value": row["reader_mm"], "unit": "mm"},
                comparison={key: row[key] for key in ("scope", "status",
                            "relative_tolerance", "absolute_tolerance_mm")},
            )
        elif row and row["scope"] == "reader_name_presence_only":
            detail.update(
                expected={"kind": "criterion", "value": "unique_name_in_both_inventories"},
                actual={"kind": "name_presence", "value": row["status"], "reader_name": row["name"]},
                comparison={"scope": row["scope"], "status": row["status"]},
            )
        else:
            actual = reader_value(value)
            if reason == "reader_refusal" and not document and result.get("reason"):
                actual = {"kind": "reader_error", "value": result["reason"]}
            if reason in {"unresolved_equation_reference", "unresolved_inch_dimension"}:
                parameter = value_at(document, path.rpartition("/")[0])
                attributes = (parameter.get("attributes") or {}) if isinstance(parameter, dict) else {}
                key = "unresolved_equation_references" if reason == "unresolved_equation_reference" else "source_text"
                if key in attributes:
                    actual["observed_metadata"] = attributes[key]
            detail.update(
                expected={"kind": "criterion" if reason in REQUIREMENTS else "unmeasured",
                          "value": REQUIREMENTS.get(reason)},
                actual=actual,
                comparison={"status": "no_comparable_observation" if reason.startswith("native_source_comparison_")
                            else "unresolved" if (path, reason) in unresolved or not document
                            else "finding_absent"},
            )
        rows.append(detail)
    return rows


def provider_failures(cases, field):
    examples = {}
    total = 0
    for case in sorted(cases):
        for member in sorted(cases[case], key=lambda item: item["file"]):
            for detail in member["failures"]:
                total += 1
                expected, actual = detail["expected"], detail["actual"]
                comparison = detail["comparison"]
                if expected["kind"] == actual["kind"] == "measurement":
                    values = (expected["value"], actual["value"])
                    if not all(type(value) in (float, int) and isfinite(value) for value in values):
                        continue
                    example = {"expected": expected, "actual": actual, "comparison": comparison}
                else:
                    summary = {"kind": actual["kind"]}
                    if actual["kind"] == "reader_value" and isinstance(actual["value"], str) and re.fullmatch(
                        r"native:(?:-?\d{1,8}|None)", actual["value"]
                    ):
                        summary["value"] = actual["value"]
                    if actual["kind"] == "name_presence":
                        summary["value"] = actual["value"]
                    if actual["kind"] == "record_type" and actual["value"] in (
                        "NativeFeatureDefinition", "NativeGeometry", "FeatureStep", "Diagnostic",
                        "ExtrusionFeature", "RevolutionFeature", "Parameter", "ParameterValue", "Sketch",
                    ):
                        summary["value"] = actual["value"]
                    if actual["kind"] == "record_type" and actual.get("diagnostic", {}).get("code") == "solidworks.part_text_properties_unavailable":
                        summary["diagnostic_code"] = actual["diagnostic"]["code"]
                    example = {"expected": expected, "actual": summary, "comparison": comparison}
                example["field"] = field
                key = json_bytes(example)
                if key in examples:
                    examples[key]["occurrences"] += 1
                elif len(examples) < 8:
                    examples[key] = {**example, "occurrences": 1}
    return {"examples": list(examples.values()), "total": total}
