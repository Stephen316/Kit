import math


def text(maximum=1000):
    return {"type": "string", "minLength": 1, "maxLength": maximum}


def integer(low, high):
    return {"type": "integer", "minimum": low, "maximum": high}


def array(item, low, high):
    return {"type": "array", "items": item, "minItems": low, "maxItems": high}


def obj(properties):
    return {"type": "object", "additionalProperties": False, "properties": properties, "required": list(properties)}


TOOLS = {
    "replay_rejection": ({"repair_id": text(40), "gap_id": text(80)}, "Replay an admitted discovery failure with bounded SDK guard tracing; preserve the neutral document and withhold controls; acquire an affirmative diagnostic receipt before source repair"),
    "repair_requests": ({}, "List admitted needs_evidence repair requests and approved source modules"),
    "retry_repair": ({"repair_id": text(40), "evidence_ids": array(text(64), 2, 12)}, "Retry an admitted repair using real acquired tool_receipt ids including source and deterministic or authenticated evidence; stage candidate for independent verification; unchanged evidence reuses its charged result"),
    "overview": ({}, "List retained verified features and investigation capabilities"),
    "search_source": ({"query": text(120), "prefix": text(160), "limit": integer(1, 40)}, "Search approved tracked source and documentation"),
    "read_source": ({"path": text(240), "start": integer(1, 100000), "lines": integer(1, 240)}, "Read sanitized source with current content pin"),
    "failure_groups": ({"feature": text(160)}, "Decode retained native captures and group semantic failures deterministically"),
    "stream_inventory": ({"feature": text(160), "quantity": text(80)}, "List opaque streams for three native measured scalar controls with one withheld"),
    "correlate": ({"feature": text(160), "quantity": text(80), "stream_id": text(80), "start": integer(0, 100000000), "length": integer(1, 262144)}, "Search deterministic encodings and validate against the withheld control locally"),
    "native_recipes": ({"feature": text(160)}, "List registered native capture modes domains and parameter defaults for a feature"),
    "capture": ({"feature": text(160), "quantity": text(80), "values": array({"type": "number"}, 3, 7), "mode": {"type": "string", "enum": ["discovery", "qualification"]}, "hypothesis": text(1600)}, "Request supported targeted controls from the frozen native executor excluding P05 holdouts"),
    "capture_status": ({"capture_id": text(80)}, "Inspect the durable owned native capture without revealing paths"),
    "resume_capture": ({"capture_id": text(80)}, "Resume an interrupted owned prepared native run through its frozen controller"),
    "wait_capture": ({"capture_id": text(80)}, "Wait for an owned capture with pause and process identity checks"),
    "loader_capability": ({}, "Report available loader analysis capability without inventing evidence"),
    "loader_follow": ({"handle": text(38), "relation": {"type": "string", "enum": ["containing_procedure", "callers", "callees", "data_xrefs", "serializer_slot5"]}}, "Follow an authenticated opaque handle through retained evidence only; uncached or quarantined edges report the exhausted capability"),
    "loader_field_summary": ({"handle": text(38), "facet": {"type": "string", "enum": ["archive_reads", "member_access", "version_gates", "fixups"]}}, "Project authenticated cached field facts without addresses or names; comparisons and stores remain partial"),
    "loader_query": ({"query": {"type": "string", "enum": ["read-object", "read-class", "serialize", "resolved-features"]}}, "Run an operator-bound local static inventory query and independently authenticate its sanitized receipt; field tracing remains unavailable"),
    "stage_edit": ({"path": text(240), "sha256": text(64), "edits": array(obj({"start": integer(1, 100000), "end": integer(1, 100000), "text": {"type": "string", "maxLength": 131072}}), 1, 12)}, "Apply pinned source edits only in the isolated proposal worktree"),
    "create_note": ({"path": text(240), "text": text(32768)}, "Create a maintained change or gotcha note for the repair"),
    "verify": ({"gap_id": text(80)}, "Independently replay staged decoder edits in a network isolated container and scan donor patterns"),
    "publish": ({"gap_id": text(80), "title": text(160), "body": text(12000)}, "Publish a repair PR only after current independent decoder verification and a change entry"),
    "stop": ({"summary": text(2400)}, "Record an evidence limitation or completed investigation and stop spending"),
    "progress_history": ({"page": integer(0, 100000000)}, "Read a bounded page of durable prior completed tool receipts with source and evidence applicability; no execution or verification is implied"),
}


SCHEMA = obj({"reason": text(2400), "action": {"anyOf": [
    obj({"tool": {"type": "string", "enum": [name]}, "arguments": obj(fields)})
    for name, (fields, _) in TOOLS.items()
]}})


def validate(value, schema=SCHEMA):
    if "anyOf" in schema:
        for choice in schema["anyOf"]:
            try:
                validate(value, choice)
                return value
            except ValueError:
                continue
        raise ValueError("action does not match an available typed tool")
    kind = schema["type"]
    valid = {"object": isinstance(value, dict), "array": isinstance(value, list), "string": isinstance(value, str),
             "integer": type(value) is int, "number": type(value) in (int, float)}[kind]
    if not valid or ("enum" in schema and value not in schema["enum"]):
        raise ValueError("action field has an invalid type or enum")
    if kind == "object":
        if set(value) != set(schema["properties"]):
            raise ValueError("action fields differ from the exact schema")
        for key in value:
            validate(value[key], schema["properties"][key])
    elif kind == "array":
        if not schema["minItems"] <= len(value) <= schema["maxItems"]:
            raise ValueError("action list exceeds its bounds")
        for item in value:
            validate(item, schema["items"])
    elif kind == "string":
        if not schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", 1000000):
            raise ValueError("action text exceeds its bounds")
    elif not math.isfinite(value) or not schema.get("minimum", -math.inf) <= value <= schema.get("maximum", math.inf):
        raise ValueError("action number exceeds finite bounds")
    return value
