import json
import re
from collections import Counter, defaultdict

from CatalogueReplay import capture_inputs, choose_cases, json_bytes, sha256
from GapRepair.Baseline import baseline
from GapRepair.FailureEvidence import failure_details, provider_failures
from InferenceGrid.BuilderDevelopment.Generation.GenerationPaths import CheckComponents
from InferenceInputs import parse_metadata, read_file
from GapRepair.FailureReport import write_evidence


CACHE_BYTES = 16 * 1024 * 1024


def native_record_type(node):
    kind = node.get("$type")
    if kind == "NativeFeatureDefinition":
        properties = node.get("object_data")
        if not isinstance(properties, dict):
            properties = {}
        values = {
            "type_id": node.get("type_id"),
            "native_class": properties.get("native_class"),
            "xml_tag": properties.get("xml_tag"),
        }
    elif kind == "NativeGeometry":
        properties = node.get("data")
        if not isinstance(properties, dict):
            properties = {}
        values = {"entity_type": node.get("entity_type"),
                "native_kind": properties.get("native_kind")}
    else:
        return None
    return {key: value for key, value in values.items()
            if type(value) is int or (isinstance(value, str) and len(value) <= 256)}


def signature(issue, document):
    """Keep record type and unresolved enum value while removing positional list indexes."""
    node = document
    owners = []
    field = []
    native_type = None
    for token in issue["path"].split("/")[1:]:
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict):
            if isinstance(node.get("$type"), str):
                owners.append(node["$type"])
                native_type = native_record_type(node) or native_type
            field.append(token)
            node = node.get(token)
        elif isinstance(node, list) and token.isascii() and token.isdecimal() and int(token) < len(node):
            field.append("[]")
            node = node[int(token)]
        else:
            field.append(token)
            node = None
    if isinstance(node, dict) and isinstance(node.get("$type"), str):
        owners.append(node["$type"])
        native_type = native_record_type(node) or native_type
    return {
        "reason": issue["reason"], "field": field, "owners": owners,
        "code": node if issue["reason"] == "uninterpreted_native_code" else None,
        **({"native_type_sha256": sha256(json_bytes(native_type))} if native_type else {}),
    }


def findings(result, document):
    issues = result.get("unresolved", [])
    if result["status"] not in {"read", "unresolved"}:
        issues = [{"reason": "reader_refusal", "path": ""}]
    groups = {}
    for issue in issues:
        rule = signature(issue, document)
        if rule["reason"] == "reader_refusal":
            rule["diagnostic_sha256"] = sha256(result.get("reason", "").encode())
        key = sha256(json_bytes(rule))
        groups.setdefault(key, (rule, []))[1].append(issue["path"])
    return groups


def witnesses(result):
    evidence = result.get("native_source_evidence") or {}
    return Counter(
        (row["scope"], row.get("name", ""), row.get("native_mm"))
        for row in evidence.get("comparisons", []) if row["status"] == "matched"
    )


def group_case(sources, bounds, baseline_cache=None, decoder=None):
    rows = []
    for name, source in sources.items():
        result, neutral = baseline(source, name, bounds[name], baseline_cache, decoder)
        document = json.loads(neutral) if neutral is not None else {}
        for key, (rule, paths) in findings(result, document).items():
            rows.append({"key": key, "rule": rule, "file": name,
                         "paths": paths, "sha256": result["source_sha256"],
                         "failures": failure_details(result, document, rule, paths)})
    return rows


def cached_groups(case, pins, role, sources, bounds, directory, baseline_cache=None, decoder=None):
    roster = {name: bound["source_sha256"] for name, bound in bounds.items()}
    binding = {"version": 3, "case": case, "bundle": pins[role],
               "report": pins["report"], "roster": roster}
    path = directory / (sha256(json_bytes(binding)) + ".json")
    try:
        cache = parse_metadata(read_file(path, CACHE_BYTES))
    except FileNotFoundError:
        rows = group_case(sources, bounds, baseline_cache, decoder)
        value = {"binding": binding, "rows": rows, "rows_sha256": sha256(json_bytes(rows))}
        encoded = json_bytes(value)
        if len(encoded) <= CACHE_BYTES:
            try:
                parse_metadata(encoded)
            except ValueError:
                return rows
            write_evidence(path, value)
        return rows
    rows = cache["rows"]
    if (
        json_bytes(cache["binding"]) != json_bytes(binding)
        or cache["rows_sha256"] != sha256(json_bytes(rows))
        or any(
            row["key"] != sha256(json_bytes(row["rule"]))
            or roster.get(row["file"]) != row["sha256"]
            or not isinstance(row["paths"], list)
            or not all(isinstance(item, str) for item in row["paths"])
            or [detail["path"] for detail in row["failures"]] != sorted(set(row["paths"]))
            for row in rows
        )
    ):
        raise ValueError("stored grouping differs from its capture binding")
    return rows


def collect(report, store, cache_directory=None, *, baseline_cache=None, decoder=None):
    selected = [
        case for case, sample in report.get("samples", {}).items()
        if sample.get("native_verified") and sample.get("status") in {"read", "decode_unresolved"}
    ]
    groups = {}
    cases = {}
    if cache_directory is not None:
        cache_directory = CheckComponents(cache_directory)
        cache_directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    for case in choose_cases(report, selected) if selected else []:
        identity = case[0]
        cases[identity] = case
        if report["samples"][identity]["status"] == "read":
            continue
        _, pins, role, sources, bounds, _, _ = capture_inputs(case, store)
        rows = (group_case(sources, bounds, baseline_cache, decoder) if cache_directory is None else
                cached_groups(case, pins, role, sources, bounds, cache_directory, baseline_cache, decoder))
        for row in rows:
            group = groups.setdefault(row["key"], {"rule": row["rule"], "cases": defaultdict(list)})
            group["cases"][identity].append({name: row[name] for name in ("file", "paths", "sha256", "failures")})
    return groups, cases


def public_finding(rule, cases):
    # Field names may contain design-authored metadata. Only static SDK vocabulary
    # and bounded comparison samples leave the host; archive names and case identities stay local.
    safe = {"feature_timeline", "sketches", "entities", "definition", "parameters",
            "metadata", "value", "operation", "length", "kind", "end_condition",
            "geometry", "attributes", "object_data", "record_data", "$tuple", "[]"}
    types = {"CadDocument", "ExtrusionFeature", "RevolutionFeature", "FeatureStep",
             "NativeFeatureDefinition", "NativeGeometry", "Sketch", "Parameter",
             "ParameterValue", "SketchEntity"}
    field = [token if token in safe else "field" for token in rule["field"]]
    return {"reason": rule["reason"] if re.fullmatch("[a-z_]{1,100}", rule["reason"]) else "reader_gap",
            "field": field,
            "record_types": [owner for owner in rule["owners"] if owner in types],
            "enum_code": rule["code"] if isinstance(rule["code"], str) and re.fullmatch(r"native:-?\d{1,8}", rule["code"]) else None,
            "cases": len(cases), "saved_files": sum(map(len, cases.values())),
            "failures": provider_failures(cases, field)}
