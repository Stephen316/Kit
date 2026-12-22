# SPDX-License-Identifier: MIT
"""Rank unresolved facts in pinned working reads. Never schedules capture or qualifies a rule."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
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


def signature(step):
    """Name the typed owner without its label, identity or dimensions."""
    attrs = step.get("attributes") or {}
    definition = step.get("definition") or {}
    kind = step.get("kind")
    return dict(kind=kind.get("value") if isinstance(kind, dict) else kind,
                native_type=attrs.get("native_type"), definition=definition.get("$type"),
                native_class=(definition.get("object_data") or {}).get("native_class") or None,
                family_code=attrs.get("family_code"), operation_code=attrs.get("operation_code"),
                termination_code=attrs.get("termination_code"), start_condition=attrs.get("start_condition"))


def housekeeping(owner):
    return bool(owner) and (owner["native_type"] in FOLDERS and owner["kind"] == "native"
                            or (owner["native_class"] or "").endswith("Folder_c"))


def normalize(reason):
    """Drop identities and measurements so one cause has one wording. Schemas, versions and codes stay distinct."""
    text = re.sub(r"sldprt:[a-z]+:\d+(?::[\w:]+)?", "#", str(reason).strip())
    return re.sub(CODES + r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w.])", "#", text)[:240]


def design(document):
    """Structure without names or values. Similar parts merge, which can only understate independence."""
    steps = [signature(s) for s in rows(document.get("feature_timeline"))]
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


def issues(document, entry):
    """Yield (stage, detail, owner step or None, evidence path) for every unresolved fact."""
    steps = rows(document.get("feature_timeline"))
    sketches = rows(document.get("sketches"))
    by_id = {s["id"]: s for s in steps}
    by_native = {(s.get("attributes") or {}).get("native_object_id"): s for s in steps}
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


def coverage(document):
    """Count what was read, so a reader that drops content cannot look like a repair."""
    result = {"sketch " + s["id"] + " " + field: len(rows(s.get(field)))
              for s in rows(document.get("sketches")) for field in ("entities", "constraints")}
    for field in ("configurations", "parameters", "support_planes", "sketches", "selections", "bodies"):
        result[field] = len(rows(document.get(field)))
    return result


def Splits():
    """Map each registered archive to its research split. Reserved files may set priority and nothing else."""
    manifest = json.loads((AUTOMATION / "Corpus.json").read_bytes())
    return {a["sha256"]: a["split"] for a in manifest["assets"] if a["kind"] == "native"}


def ReadPart(path, entry, folder, revision, digest_file):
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
    reach = dependents(steps)
    gaps = {}
    for stage, detail, step, evidence in issues(document, entry):
        owner = signature(step) if step else None
        key = dict(stage=stage, reason=normalize(detail), owner=owner, category=category(owner, str(detail).strip()))
        gap = gaps.setdefault(digest(key), dict(key, occurrences=0, features=set(), evidence=[]))
        gap["occurrences"] += 1
        if step:
            gap["features"].add(step["id"])
        if len(gap["evidence"]) < 4 and evidence not in gap["evidence"]:
            gap["evidence"].append(evidence)
    for gap in gaps.values():
        gap["blocked"] = len(set().union(*(reach[f] for f in gap["features"]))) if gap["features"] else 0
        gap["features"] = sorted(gap["features"])
    return dict(design=design(document), strict=entry["strict"], gaps=gaps, coverage=coverage(document),
                roster=sorted([s["id"], (s.get("attributes") or {}).get("native_type")] for s in steps
                              if not housekeeping(signature(s))))


def Rank(documents, holds, output, revision, digest_file):
    """Group facts by cause. Identical bytes count once and similar structures share one design."""
    parts, unavailable, paths = {}, {}, {}
    for path, entry in sorted(documents.items()):
        if not path.lower().endswith(".sldprt"):
            continue
        pin = entry["sha256"]
        paths.setdefault(pin, []).append(path)
        try:
            part = ReadPart(path, entry, output, revision, digest_file)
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
    ranked = sorted(groups.values(), key=lambda r: (CATEGORIES.index(r["category"]), -r["designs"], -r["blocked"],
                                                    -r["files"], order[r["confidence"]], r["gap"]))
    return dict(schema_version=1, scope="research_only", capture_authorized=False, native_acceptance="not_established",
                reader_revision=revision, rule_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                parts={pin: dict(paths=sorted(paths[pin]), design=p["design"], strict=p["strict"],
                                 split=splits.get(pin, "unregistered"), coverage=p["coverage"], roster=p["roster"], gaps=sorted(g[:16] for g in p["gaps"]))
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
        stops = {digest([known[g]["stage"], known[g]["owner"]]) for g in added}
        moved = {g for g in gone if digest([known[g]["stage"], known[g]["owner"]]) in stops}
        # A crash hides facts, so gaps that vanish beside a new fault are not repairs.
        masked = any(known[g]["category"] in ("tool_fault", "infrastructure") for g in added)
        refused = ("features disappeared" if lost else "covered content decreased" if shrunk else "strict read regressed" if weaker else
                   "a new fault can hide findings" if masked else None)
        result[pin] = dict(paths=old["paths"], closed=[] if refused else sorted(gone - moved), moved=sorted(moved),
                           added=sorted(added), remaining=len(new["gaps"]), refused=refused, lost_features=lost,
                           decreased=shrunk)
    return dict(parts=result, **{k: sum(len(r[k]) for r in result.values()) for k in ("closed", "moved", "added")},
                gaps={g: {k: known[g][k] for k in ("stage", "reason", "owner", "category")}
                      for r in result.values() for k in ("closed", "moved", "added") for g in r[k]},
                refused=sum(bool(r["refused"]) for r in result.values()), native_acceptance="not_established")
