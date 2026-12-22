# SPDX-License-Identifier: MIT
"""Rank unresolved facts in pinned working reads. Never schedules capture or qualifies a rule."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import error as StructError
import re
import sys

AUTOMATION = Path(__file__).resolve().parents[3]
if str(AUTOMATION) not in sys.path:
    sys.path.insert(0, str(AUTOMATION))
from ReaderEvidence import reader_evidence
from Records import digest

# Every read carries these until independent and native evidence exists. They are acceptance gates, not format gaps.
STANDING = {"independent_source_inventory_and_native_acceptance_unavailable"}
FOLDERS = {"Ambient", "Annotations", "Comments", "Design Binder", "Directional", "Equations", "Exploded Views",
           "Favorites", "Folder", "History", "Lights and Cameras", "Lights, Cameras and Scene", "Markups", "Notes",
           "SOLIDWORKS Materials", "Selection Sets", "Sensors", "Solid Bodies", "Surface Bodies", "Tables"}
# These receipt fields hold one focused reader each. A hold here is more specific than the neutral document.
READERS = ("directions", "merge_results", "directed_depths", "midplane_extents", "plane_extents", "end_planes",
           "thin_extents", "offset_switches", "tangent_switches", "fillet_radii", "mirror", "cut_read",
           "hole_ends", "hole_supports", "hole_placements", "hole_diameters", "property_read")
FAULT = re.compile(r"unexpected keyword argument|positional argument|values to unpack|has no attribute|"
                   r"object is not |No module named|cannot import name|is not defined|^'[^']*'$|^\d+$|"
                   r"index out of range|SyntaxError|ImportError|NameError|AttributeError|TypeError")
OUTAGE = re.compile(r"timeout|timed out|MemoryError|No space left|Permission denied|"
                    r"changed (?:before|during)|reader checkout changed", re.I)
GENERATION = re.compile(r"unsupported SOLIDWORKS archive generation")
# A number after one of these words names a different fact, unlike a count, identity or measurement.
CODES = "".join("(?<!" + word + ")" for word in (
    "schema ", "version ", "native:", "code ", "codes ", "kind ", "type ", "mode ", "family ", "operation ",
    "termination ", "condition ", "status ", "state ", "tag ", "class ", "generation "))
CATEGORIES = ("format", "housekeeping", "tool_fault", "infrastructure")


def rows(value):
    return value["$tuple"] if isinstance(value, dict) and isinstance(value.get("$tuple"), list) else []


def is_tuple(value):
    return isinstance(value, dict) and set(value) == {"$tuple"} and isinstance(value["$tuple"], list)


def signature(step, identities=None):
    """Name the typed owner without its label, identity or dimensions."""
    attrs = step.get("attributes") or {}
    definition = step.get("definition") or {}
    kind = step.get("kind")
    identity = (identities or {}).get(step.get("id")) or {}
    return dict(kind=kind.get("value") if isinstance(kind, dict) else kind,
                native_type=attrs.get("native_type"), definition=definition.get("$type"),
                native_class=(definition.get("object_data") or {}).get("native_class") or
                             (identity.get("native_class") if identity.get("status") == "identified" else None),
                family_code=attrs.get("family_code"), operation_code=attrs.get("operation_code"),
                termination_code=attrs.get("termination_code"), start_condition=attrs.get("start_condition"))


def housekeeping(owner):
    return bool(owner) and (owner["native_type"] in FOLDERS and owner["kind"] == "native"
                            or (owner["native_class"] or "").endswith("Folder_c"))


def normalize(reason):
    """Drop identities and measurements so one cause has one wording. Schemas, versions and codes stay distinct."""
    text = re.sub(r"sldprt:[a-z]+:\d+(?::[\w:]+)?", "#", str(reason).strip())
    return re.sub(CODES + r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])", "#", text)[:240]


def design(document, identities=None):
    """Structure without names or values. Similar parts merge, which can only understate independence."""
    steps = [signature(s, identities) for s in rows(document.get("feature_timeline"))]
    sketches = [sorted(Counter((e.get("geometry") or {}).get("$type") for e in rows(s.get("entities"))).items(),
                       key=str) for s in rows(document.get("sketches"))]
    return digest([[s for s in steps if not housekeeping(s)], sketches])


def dependents(steps):
    """Count the features that cannot be rebuilt until each feature is understood."""
    children = {}
    for step in steps:
        for parent in rows(step.get("input_feature_ids")):
            children.setdefault(parent, set()).add(step["id"])
    result = {}
    for step in steps:
        seen, stack = set(), [step["id"]]
        while stack:
            for child in children.get(stack.pop(), ()):
                if child not in seen:
                    seen.add(child)
                    stack.append(child)
        result[step["id"]] = seen - {step["id"]}
    return result


def category(owner, reason):
    if OUTAGE.search(reason):
        return "infrastructure"
    if FAULT.search(reason):
        return "tool_fault"
    return "housekeeping" if housekeeping(owner) else "format"


def held(value):
    if isinstance(value, dict):
        if value.get("status") == "held":
            yield value
        elif "status" not in value:
            for owner, item in value.items():
                if isinstance(item, dict) and item.get("status") == "held":
                    yield dict(item, owner=owner)
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, dict) and item.get("status") == "held":
                yield item


def span(row, role):
    provenance = row.get("provenance") or {}
    spans = [s for s in rows(provenance.get("spans")) if s.get("record_kind") == role]
    if provenance.get("adapter") != "solidworks.sldprt" or len(spans) != 1:
        return None
    value = spans[0]
    if (not isinstance(value.get("stream"), str) or type(value.get("offset")) is not int
            or type(value.get("length")) is not int or value["offset"] < 0 or value["length"] <= 0):
        return None
    return value


def class_identities(path, pin, steps, cache):
    from ClassIdentity import identify_class, _source
    results = {}
    pending = []
    for step in steps:
        definition = step.get("definition") or {}
        data = definition.get("object_data") or {}
        if definition.get("$type") != "NativeFeatureDefinition" or data.get("native_class"):
            continue
        native = (step.get("attributes") or {}).get("native_object_id")
        proof = span(step, "feature-record")
        key = (pin, native, json.dumps(proof, sort_keys=True))
        if (sum((s.get("attributes") or {}).get("native_object_id") == native for s in steps) != 1
                or sum(s.get("id") == step.get("id") for s in steps) != 1):
            cache[key] = dict(status="held", native_class=None, schema=None, evidence=None, reason="ambiguous_neutral_owner")
        elif key not in cache:
            pending.append((key, native, proof))
        results[step["id"]] = key
    if pending:
        raw = Path(path).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError("original source changed")
        failed = cache.get(("source_failed", pin), False)
        if not failed and any(type(native) is int and native > 0 and proof for _, native, proof in pending):
            try:
                _source(raw)
            except (ValueError, TypeError, KeyError, IndexError, AttributeError, StructError, OverflowError):
                failed = cache[("source_failed", pin)] = True
        for key, native, proof in pending:
            if key not in cache:
                cache[key] = (dict(status="held", native_class=None, schema=None, evidence=None,
                                   reason="source_or_map_unavailable") if failed and type(native) is int
                              and native > 0 and proof else identify_class(raw, native, proof or {}))
    return {identity: cache[key] for identity, key in results.items()}


def representation(document):
    """Link records only through unique source-owned IDs and compatible provenance."""
    steps = rows(document.get("feature_timeline"))
    sketches = rows(document.get("sketches"))
    planes = rows(document.get("support_planes"))
    result = {}
    for index, step in enumerate(steps):
        attrs = step.get("attributes") or {}
        kind, native = attrs.get("native_type"), attrs.get("native_object_id")
        if kind not in ("Plane", "Sketch") or (step.get("definition") or {}).get("$type") not in (None, "NativeFeatureDefinition"):
            continue
        feature_span = span(step, "feature-record")
        proof = step.get("provenance") or {}
        unique = (type(native) is int and native > 0 and step.get("id") == f"sldprt:feature:{native}"
                  and proof.get("native_id") == str(native) and feature_span is not None
                  and sum((s.get("attributes") or {}).get("native_object_id") == native for s in steps) == 1)
        outcome, reason, target, candidate = "undecoded", "feature record has no verified decoded owner", None, None
        if ((step.get("definition") or {}).get("object_data") or {}).get("native_class") == "moOriginProfileFeature_c":
            reason = "origin class reported; origin identity and placement unverified"
        if kind == "Plane" and unique:
            matches = [(i, p) for i, p in enumerate(planes) if p.get("id") == f"sldprt:plane:{native}"]
            if len(matches) == 1 and sum((p.get("attributes") or {}).get("native_object_id") == native for p in planes) == 1:
                i, plane = matches[0]
                ps = span(plane, "support-plane-frame")
                pa = plane.get("attributes") or {}
                pp = plane.get("provenance") or {}
                if (plane.get("$type") == "SupportPlane" and pa.get("native_object_id") == native
                        and pp.get("native_id") == str(native) and ps
                        and ps["stream"] == feature_span["stream"]
                        and ps["offset"] < feature_span["offset"] + feature_span["length"]
                        and feature_span["offset"] < ps["offset"] + ps["length"]
                        and (plane.get("transform") or {}).get("$type") == "Transform"
                        and all(((plane["transform"].get(k) or {}).get("$type") == "Vector3")
                                for k in ("origin", "x_axis", "y_axis", "z_axis"))):
                    target = f"/support_planes/$tuple/{i}"
                    outcome = "partial"
                    reason = ("principal plane placement and identity unverified (reader assigns by order)"
                              if pa.get("principal") is True else
                              "plane frame represented; construction parameters not decoded")
        elif kind == "Sketch" and unique:
            target_id = step.get("sketch_id")
            matches = [(i, s) for i, s in enumerate(sketches) if s.get("id") == target_id]
            if (target_id == f"sldprt:sketch:{native}" and len(matches) == 1
                    and sum((s.get("attributes") or {}).get("native_object_id") == native for s in sketches) == 1):
                i, sketch = matches[0]
                ss, sa = span(sketch, "sketch-record"), sketch.get("attributes") or {}
                sp = sketch.get("provenance") or {}
                plane_id = sketch.get("support_plane_id")
                plane_matches = [p for p in planes if p.get("id") == plane_id]
                sketch_owner = (sketch.get("$type") == "Sketch" and sa.get("native_object_id") == native
                                and sp.get("native_id") == str(native) and sp.get("adapter") == "solidworks.sldprt"
                                and is_tuple(sketch.get("entities")) and is_tuple(sketch.get("constraints")))
                exact_record = bool(ss and all(ss[k] == feature_span[k] for k in ("stream", "offset", "length")))
                if sketch_owner:
                    candidate, outcome = f"/sketches/$tuple/{i}", "partial_unbound"
                    reason = ("sketch represented; support plane binding unverified" if exact_record else
                              "sketch candidate has entities and constraints; record provenance unverified")
                if (sketch_owner and exact_record
                        and len(plane_matches) == 1 and isinstance(plane_id, str)
                        and sum((p.get("attributes") or {}).get("native_object_id") == sa.get("support_plane_native_id") for p in planes) == 1
                        and plane_id == f"sldprt:plane:{sa.get('support_plane_native_id')}"
                        and (plane_matches[0].get("attributes") or {}).get("native_object_id") == sa.get("support_plane_native_id")):
                    target, outcome = candidate, "partial"
                    reason = "sketch represented; entity and constraint completeness and placement unverified"
        result[str(index)] = dict(outcome=outcome, reason=reason, feature_id=step.get("id"),
                                  feature_path=f"/feature_timeline/$tuple/{index}", target_path=target,
                                  candidate_path=candidate if outcome == "partial_unbound" else None)
    return result


def issues(document, entry, representations):
    """Yield (stage, detail, owner step or None, evidence path) for every unresolved fact."""
    steps = rows(document.get("feature_timeline"))
    sketches = rows(document.get("sketches"))
    by_id = {s["id"]: s for s in steps}
    by_native = {(s.get("attributes") or {}).get("native_object_id"): s for s in steps}
    for index, step in enumerate(steps):
        record = representations.get(str(index))
        if record:
            target = record["target_path"] or record["candidate_path"]
            yield "undecoded_feature", record["reason"], step, record["feature_path"] + (" -> " + target if target else "")
        definition = step.get("definition") or {}
        # The reader leaves this null without a finding, so a dependent rule would otherwise fail unexplained.
        if (definition.get("$type") == "ExtrusionFeature" and definition.get("direction") is None
                and not step.get("suppressed")):
            yield ("missing_extrusion_direction", "extrusion direction absent without a reader finding", step,
                   f"/feature_timeline/$tuple/{index}/definition/direction")
    for issue in reader_evidence(document, limit=20000000)["unresolved"]:
        reason, path = issue["reason"], issue["path"]
        parts = path.split("/")
        # Diagnostics are read from the findings list, where recovered entries were already removed.
        if reason in STANDING or reason == "reader_diagnostic" or path == "/metadata/solidworks_source_bytes":
            continue
        step = sketch = None
        if len(parts) > 3 and parts[2] == "$tuple" and parts[3].isdigit():
            index = int(parts[3])
            step = steps[index] if parts[1] == "feature_timeline" and index < len(steps) else None
            sketch = sketches[index] if parts[1] == "sketches" and index < len(sketches) else None
        if step is not None:
            if reason in ("native_only_record", "retained_bytes_are_not_portable_semantics",
                          "missing_feature_definition"):
                if parts[3] in representations and reason == "retained_bytes_are_not_portable_semantics":
                    yield "retained_record_bytes", "record bytes not explained", step, path
                elif not (parts[3] in representations and path == representations[parts[3]]["feature_path"] + "/definition"):
                    yield "undecoded_feature", "feature record has no portable definition", step, path
            elif reason == "uninterpreted_native_code":
                yield "uninterpreted_code", parts[-1] + " " + issue["value"], step, path
            else:
                yield "unverified_semantics", reason, step, path
        elif sketch is not None:
            if reason == "uninterpreted_native_code":
                yield "sketch_operand", "relation operand " + ":".join(issue["value"].split(":")[:2]), None, path
            else:
                entity = rows(sketch.get("entities"))
                label = None
                if "entities" in parts and parts[-1] != "entities":
                    row = entity[int(parts[parts.index("entities") + 2])]
                    label = (row.get("attributes") or {}).get("semantic")
                yield "undecoded_sketch", "native sketch geometry " + str(label), None, path
        else:
            yield "unowned", reason, None, re.sub(r"/\d+", "/#", path)
    for finding in entry.get("findings", []):
        found = [by_native[int(i)] for i in re.findall(r"(?:^|[ ,])(\d+):", finding["message"])
                 if int(i) in by_native]
        if finding["code"] == "sldprt.native_record_unresolved" and found:
            for step in found:
                yield "missing_name_record", "native name record unavailable", step, finding["message"][:240]
        else:
            yield finding["code"], finding["message"], None, finding["message"][:240]
    for field in READERS:
        for item in held(entry.get(field)):
            step = by_id.get(item.get("owner")) or by_native.get(item.get("owner_id"))
            stage, reason = field, item.get("reason") or "no recorded reason"
            if GENERATION.search(reason):
                stage, step = "archive_generation", None
            yield stage, reason, step, field
    if entry.get("scalar_hold"):
        yield "typed_scalars", entry["scalar_hold"], None, "scalar_hold"
    for item in held(entry.get("scalar_projection")):
        yield "scalar_projection", item.get("reason") or "no recorded reason", None, "scalar_projection"
    comparison = entry.get("relationships")
    if comparison:
        from Independent.WorkingRelationships import unresolved
        for stage, reason in unresolved(comparison):
            if GENERATION.search(reason):
                stage = "archive_generation"
            yield "relationship_" + stage if stage != "archive_generation" else stage, reason, None, "relationships"
    for error in entry.get("errors", []):
        yield "strict_read", error.strip().splitlines()[-1], None, "errors"


def exact_field(stage, step, evidence):
    """Name a field only when this particular finding identifies that field."""
    if not step or not isinstance(evidence, str):
        return None
    match = re.fullmatch(r"/feature_timeline/\$tuple/\d+/definition/([A-Za-z_][A-Za-z_0-9]*)(/value)?", evidence)
    if not match:
        return None
    name, value_suffix = match.groups()
    definition = step.get("definition") or {}
    if stage == "missing_extrusion_direction" and name == "direction" and not value_suffix:
        return name
    value = definition.get(name)
    if (stage == "uninterpreted_code" and value_suffix and isinstance(value, dict)
            and isinstance(value.get("$enum"), str) and isinstance(value.get("value"), str)
            and value["value"].startswith("native:")):
        return name
    return None


def coverage(document, representations):
    """Count what was read, so a reader that drops content cannot look like a repair."""
    result = {"sketch " + s["id"] + " " + field: len(rows(s.get(field)))
              for s in rows(document.get("sketches")) for field in ("entities", "constraints")}
    for field in ("configurations", "parameters", "support_planes", "sketches", "selections", "bodies"):
        result[field] = len(rows(document.get(field)))
    result.update({"represented " + str(value["feature_id"]): int(value["outcome"] == "partial")
                   for key, value in representations.items()})
    return result


def Splits():
    """Map each registered archive to its research split. Reserved files may set priority and nothing else."""
    manifest = json.loads((AUTOMATION / "Corpus.json").read_bytes())
    return {a["sha256"]: a["split"] for a in manifest["assets"] if a["kind"] == "native"}


def ReadPart(path, entry, folder, revision, digest_file, identity_cache=None):
    if entry["revision"] != revision:
        raise ValueError("reader revision differs from the ranked run")
    if digest_file(Path(path)) != entry["sha256"]:
        raise ValueError("original source changed")
    raw = (folder / entry["directory"] / "document.json").read_bytes()
    if sha256(raw).hexdigest() != entry["document"]:
        raise ValueError("neutral document changed")
    document = json.loads(raw)
    if document["source"]["sha256"] != entry["sha256"]:
        raise ValueError("neutral document belongs to another source")
    steps = rows(document.get("feature_timeline"))
    identities = class_identities(path, entry["sha256"], steps, identity_cache if identity_cache is not None else {})
    representations = representation(document)
    reach = dependents(steps)
    gaps = {}
    for stage, detail, step, evidence in issues(document, entry, representations):
        owner = signature(step, identities) if step else None
        key = dict(stage=stage, reason=normalize(detail), owner=owner, category=category(owner, str(detail).strip()))
        field = exact_field(stage, step, evidence)
        if field is not None:
            key["field"] = field
        gap = gaps.setdefault(digest(key), dict(key, occurrences=0, features=set(), evidence=[]))
        gap["occurrences"] += 1
        if step:
            gap["features"].add(step["id"])
        if len(gap["evidence"]) < 4 and evidence not in gap["evidence"]:
            gap["evidence"].append(evidence)
    for gap in gaps.values():
        gap["blocked"] = len(set().union(*(reach[f] for f in gap["features"]))) if gap["features"] else 0
        gap["features"] = sorted(gap["features"])
    return dict(design=design(document, identities), strict=entry["strict"], gaps=gaps, coverage=coverage(document, representations),
                representations=representations, class_identities=identities,
                roster=sorted([s["id"], (s.get("attributes") or {}).get("native_type")] for s in steps
                              if not housekeeping(signature(s))))


def Rank(documents, holds, output, revision, digest_file):
    """Group facts by cause. Identical bytes count once and similar structures share one design."""
    parts, unavailable, paths, identity_cache = {}, {}, {}, {}
    for path, entry in sorted(documents.items(), key=lambda pair: (pair[1]["sha256"], pair[0])):
        if not path.lower().endswith(".sldprt"):
            continue
        pin = entry["sha256"]
        paths.setdefault(pin, []).append(path)
        try:
            part = ReadPart(path, entry, output, revision, digest_file, identity_cache)
            known = parts.setdefault(pin, part)
            if {k: v["occurrences"] for k, v in known["gaps"].items()} != {
                    k: v["occurrences"] for k, v in part["gaps"].items()}:
                raise ValueError("identical sources produced different findings")
        except (OSError, KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
            unavailable[pin] = str(exc)[:240] or type(exc).__name__
    # A part that no reader could open has no document but still needs an owner.
    for path, reason in sorted(holds.items()):
        source = Path(path)
        if path in documents or source.suffix.lower() != ".sldprt" or not source.is_file():
            continue
        pin = digest_file(source)
        paths.setdefault(pin, []).append(path)
        lines = reason.replace(" | ", "\n").strip().splitlines() or ["no recorded reason"]
        key = dict(stage="part_read", reason=normalize(lines[-1]), owner=None, category=category(None, lines[-1]))
        parts.setdefault(pin, dict(design="unread:" + pin, strict=False, roster=[], coverage={}, gaps={
            digest(key): dict(key, occurrences=1, features=[], blocked=0, evidence=[lines[-1][:240]])}))
    for pin in unavailable:
        parts.pop(pin, None)
    splits = Splits()
    groups = {}
    for pin, part in sorted(parts.items()):
        for identity, gap in part["gaps"].items():
            row = groups.setdefault(identity, dict(gap=identity[:16], stage=gap["stage"], reason=gap["reason"],
                owner=gap["owner"], category=gap["category"], designs=set(), sources={}, blocked=0, occurrences=0))
            if "field" in gap:
                row["field"] = gap["field"]
            row["designs"].add(part["design"])
            row["blocked"] += gap["blocked"]
            row["occurrences"] += gap["occurrences"]
            row["sources"][pin] = dict(features=gap["features"], evidence=gap["evidence"])
    for row in groups.values():
        row["designs"] = len(row["designs"])
        row["files"] = len(row["sources"])
        row["usable_sources"] = [p for p in row["sources"] if splits.get(p) not in ("holdout", "quarantine")]
        owner = row["owner"]
        # Confidence describes the grouping only. It never states that a cause is proven.
        row["confidence"] = ("exact_class" if owner and owner["native_class"] else
                             "typed_owner" if owner else "message_only")
    order = {"exact_class": 0, "typed_owner": 1, "message_only": 2}
    ranked = sorted(groups.values(), key=lambda r: (CATEGORIES.index(r["category"]), r["stage"] == "retained_record_bytes", -r["designs"], -r["blocked"],
                                                    -r["files"], order[r["confidence"]], r["gap"]))
    return dict(schema_version=1, scope="research_only", capture_authorized=False, native_acceptance="not_established",
                reader_revision=revision, rule_sha256=sha256(b"".join(Path(p).read_bytes() for p in (__file__, Path(__file__).with_name("ClassIdentity.py"), AUTOMATION / "ReaderEvidence.py"))).hexdigest(),
                parts={pin: dict(paths=sorted(paths[pin]), design=p["design"], strict=p["strict"],
                                 split=splits.get(pin, "unregistered"), coverage=p["coverage"], roster=p["roster"],
                                 representations=p.get("representations", {}), class_identities=p.get("class_identities", {}),
                                 gaps=sorted(g[:16] for g in p["gaps"]))
                       for pin, p in sorted(parts.items())},
                designs=len({p["design"] for p in parts.values()}), unavailable=unavailable, ranked=ranked)


def Compare(before, after):
    """Report what a new reader closed on the same originals. A lost feature never counts as a repair."""
    if before.get("schema_version") != 1 or after.get("schema_version") != 1:
        raise ValueError("unsupported ranking schema")
    if not before["parts"] or before["parts"].keys() != after["parts"].keys():
        raise ValueError("comparison requires the same nonempty source roster")
    if before["unavailable"] or after["unavailable"]:
        raise ValueError("comparison requires complete evidence on both sides")
    if before["rule_sha256"] != after["rule_sha256"]:
        raise ValueError("rankings used different grouping rules")
    known = {r["gap"]: r for report in (before, after) for r in report["ranked"]}
    result = {}
    for pin, old in before["parts"].items():
        new = after["parts"][pin]
        lost = [row for row in old["roster"] if row not in new["roster"]]
        weaker = old["strict"] and not new["strict"]
        shrunk = sorted(k for k, count in old["coverage"].items() if new["coverage"].get(k, 0) < count)
        gone, added = set(old["gaps"]) - set(new["gaps"]), set(new["gaps"]) - set(old["gaps"])
        # The same reader stopping on the same owner for another reason is movement, not a repair.
        stops = {digest([known[g]["stage"], known[g]["owner"], known[g].get("field")]) for g in added}
        moved = {g for g in gone if digest([known[g]["stage"], known[g]["owner"], known[g].get("field")]) in stops}
        # A crash hides facts, so gaps that vanish beside a new fault are not repairs.
        masked = any(known[g]["category"] in ("tool_fault", "infrastructure") for g in added)
        refused = ("features disappeared" if lost else "covered content decreased" if shrunk else "strict read regressed" if weaker else
                   "a new fault can hide findings" if masked else None)
        result[pin] = dict(paths=old["paths"], closed=[] if refused else sorted(gone - moved), moved=sorted(moved),
                           added=sorted(added), remaining=len(new["gaps"]), refused=refused, lost_features=lost,
                           decreased=shrunk)
    return dict(parts=result, **{k: sum(len(r[k]) for r in result.values()) for k in ("closed", "moved", "added")},
                gaps={g: {k: known[g][k] for k in ("stage", "reason", "owner", "category", "field") if k in known[g]}
                      for r in result.values() for k in ("closed", "moved", "added") for g in r[k]},
                refused=sum(bool(r["refused"]) for r in result.values()), native_acceptance="not_established")
