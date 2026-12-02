"""Audit the frozen reduced-intent reference rows against both native graphs."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PINS = (
    (
        "4988e81dd71c1907e94c64af930d5271b08954868715f754db2db8c0fd1d9be2",
        {
            "SourceToCandidateDesign.json": "a2d8dd58588a1079c91ee59582da9d4ef56ca65b33460b04bb49e167ddbc20fd",
            "SourceToCandidateFull.json": "cd491dc1a47b7c0fcb186a16a0286e8237cead02d61e0f4e29455b1d0a2a8cb2",
            "SourceToTargetIntent.json": "b652f370a509b663adcf1ba529aee0de04c137a0e8ea22540856c578736fec16",
        },
    ),
    ("b0de16262ee7a7ccd8490fa6f7c69ebc910405caa871f962ed8b2262a3bb52a4", {}),
)
EXPECTED = {
    "default_timeline_membership": 24,
    "default_timeline_owner": 24,
    "saved_corner_membership": 4,
    "saved_corner_owner": 4,
    "unused_datum_membership": 2,
    "unused_datum_owner": 2,
    "axis_selection_membership": 1,
    "axis_selection_owner": 1,
    "axis_selection_sketch_endpoint": 1,
    "sketch_front_feature_dependency": 1,
    "reduced_intent_linked_depth": 1,
}
COLUMNS = [
    "classification",
    "role",
    "report_reason",
    "source_owner",
    "source_target",
    "candidate_owner",
    "candidate_target",
    "intent_owner",
    "intent_target",
    "source_count",
    "candidate_count",
    "intent_count",
]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(folder, file, pin):
    path = folder / file
    require(sha(path) == pin, f"unexpected SHA-256 for {file}")
    return json.loads(path.read_bytes())


def match_map(report):
    pairs = report["matches"]
    mapping = {pair["left"]: pair["right"] for pair in pairs}
    require(
        len(mapping) == len(set(mapping.values())) == len(pairs),
        "invalid node correspondence",
    )
    return mapping


def links(nodes):
    return Counter(
        (owner, link["role"], link["target"])
        for owner, node in nodes.items()
        for link in node["links"]
    )


def verify_direct(source, candidate, comparison):
    mapping = match_map(comparison)
    require(
        set(mapping) == source.keys() and set(mapping.values()) == candidate.keys(),
        "incomplete native correspondence",
    )
    require(
        not any(
            comparison[key]
            for key in ("unmatched_left", "unmatched_right", "reference_differences")
        ),
        "native comparison has missing references",
    )
    inverse = {value: key for key, value in mapping.items()}
    left, right = links(source), links(candidate)
    for edges, other, translate in ((left, right, mapping), (right, left, inverse)):
        converted = Counter(
            {
                (translate[owner], role, translate[target]): count
                for (owner, role, target), count in edges.items()
            }
        )
        require(
            converted == other, "native reference multiset differs in one direction"
        )
    return mapping, sum(left.values()), len(left)


def classify(role, reason, source_owner, source_target):
    categories = {
        "feature_timeline": "default_timeline_membership",
        "entities": "saved_corner_membership",
        "support_planes": "unused_datum_membership",
        "selections": "axis_selection_membership",
        "/definition/AlongParameterId": "reduced_intent_linked_depth",
        "/path/0/entity_id": "axis_selection_sketch_endpoint",
    }
    if role == "owned_by":
        return {
            "feature": "default_timeline_owner",
            "sketch": "saved_corner_owner",
            "plane": "unused_datum_owner",
            "selection": "axis_selection_owner",
        }[source_owner.split(":")[1]]
    if role == "/input_feature_ids/0":
        require(
            source_target == "sldprt:feature:2",
            "unexpected principal feature reference",
        )
        if reason == "unmatched_node":
            require(source_owner == "sldprt:feature:5", "unexpected Origin identity")
            return "origin_front_feature_dependency"
        return "sketch_front_feature_dependency"
    return categories[role]


def encode_rows(rows, direct, intent_map, graphs):
    source_nodes, candidate_nodes, intent_nodes = graphs
    source_edges, candidate_edges, intent_edges = map(links, graphs)
    mirror = Counter()
    result = []
    for row in rows:
        role, reason = row["role"], row["reason"]
        if reason == "unmatched_node":
            require(row["side"] == "left", "unexpected unmatched intent owner")
            owner, target = row["node"], row["target"]
            require(
                owner not in intent_map, "unmatched native owner has an intent match"
            )
            intent_owner = intent_target = None
            native_count, intent_count = row["count"], 0
            reversed_row = dict(
                row, side="right", node=direct[owner], target=direct[target]
            )
        else:
            owner, target = row["left"], row["left_target"]
            intent_owner, intent_target = row["right"], row["right_target"]
            native_count, intent_count = row["left_count"], row["right_count"]
            require(
                intent_map[owner] == intent_owner
                and intent_map.get(target) == intent_target,
                "unexpected omitted intent target",
            )
            reversed_row = {
                "left": intent_owner,
                "left_target": intent_target,
                "left_count": intent_count,
                "right": direct[owner],
                "right_target": direct.get(target),
                "right_count": native_count,
                "role": role,
                "reason": reason,
            }
        candidate_owner, candidate_target = direct[owner], direct.get(target)
        require(
            owner in source_nodes and target in source_nodes,
            "native edge endpoint missing from source",
        )
        require(
            candidate_owner in candidate_nodes and candidate_target in candidate_nodes,
            "native edge endpoint missing from candidate",
        )
        if intent_owner is not None:
            require(
                intent_owner in intent_nodes
                and (intent_target is None or intent_target in intent_nodes),
                "intent endpoint is unresolved",
            )
        observed = (
            source_edges[owner, role, target],
            candidate_edges[candidate_owner, role, candidate_target],
            intent_edges[intent_owner, role, intent_target],
        )
        require(
            observed == (native_count, native_count, intent_count),
            "reference multiplicity varies from report",
        )
        category = classify(role, reason, owner, target)
        result.append(
            [
                category,
                role,
                reason,
                owner,
                target,
                candidate_owner,
                candidate_target,
                intent_owner,
                intent_target,
                *observed,
            ]
        )
        mirror[json.dumps(reversed_row, sort_keys=True)] += 1
    return result, mirror


def audit(folder, pins, checkout):
    manifest_pin, prior_reports = pins
    manifest = load(folder, "Manifest.json", manifest_pin)
    files = {**manifest["files"], **prior_reports}
    old = bool(prior_reports)
    reports = (
        (
            "SourceToCandidateDesign.json",
            "SourceToCandidateFull.json",
            "SourceToTargetIntent.json",
        )
        if old
        else (
            "source_to_candidate_design.json",
            "source_to_candidate_full.json",
            "source_to_target_intent.json",
        )
    )
    direct, full, intent = (load(folder, name, files[name]) for name in reports)
    reversed_report = load(
        folder, "IntentComparison.json", files["IntentComparison.json"]
    )["intent_comparison"]
    code = direct["implementation_sha256"]
    for report in (full, intent, reversed_report):
        require(
            report["implementation_sha256"] == code,
            "comparison implementations disagree",
        )
    for name, digest in code.items():
        require(
            sha(checkout / "re/automation" / name) == digest,
            f"comparison implementation differs for {name}",
        )

    from SemanticComparison import document_input
    from SemanticGraph import build_graph

    docs = {}
    for label in (
        "SourceDesign",
        "CandidateDesign",
        "SourceFull",
        "CandidateFull",
        "TargetIntent",
    ):
        name = f"{label}.json"
        docs[label] = build_graph(document_input(folder / name, files[name]), "mm")[
            "nodes"
        ]
    mapping, design_total, design_distinct = verify_direct(
        docs["SourceDesign"], docs["CandidateDesign"], direct["comparison"]
    )
    full_mapping, full_total, full_distinct = verify_direct(
        docs["SourceFull"], docs["CandidateFull"], full["comparison"]
    )
    require(mapping == full_mapping, "full and design native owners disagree")

    intent_map = match_map(intent["comparison"])
    mirrored_map = match_map(reversed_report["comparison"])
    require(
        mirrored_map == {value: mapping[key] for key, value in intent_map.items()},
        "mirrored intent correspondence differs",
    )
    missing = set(docs["SourceDesign"]) - set(intent_map)
    require(
        missing == set(intent["comparison"]["unmatched_left"])
        and {mapping[key] for key in missing}
        == set(reversed_report["comparison"]["unmatched_right"]),
        "omitted native node inventories differ",
    )
    rows, mirror = encode_rows(
        intent["comparison"]["reference_differences"],
        mapping,
        intent_map,
        (docs["SourceDesign"], docs["CandidateDesign"], docs["TargetIntent"]),
    )
    require(
        mirror
        == Counter(
            json.dumps(row, sort_keys=True)
            for row in reversed_report["comparison"]["reference_differences"]
        ),
        "mirrored intent discrepancy roster differs",
    )
    return rows, {
        "sdk_revision": manifest["sdk_revision"],
        "manifest_sha256": manifest_pin,
        "report_sha256": {
            name: files[name] for name in (*reports, "IntentComparison.json")
        },
        "native_matched_nodes": len(mapping),
        "intent_matched_nodes": len(intent_map),
        "native_nodes_absent_from_intent": len(missing),
        "design_reference_count": design_total,
        "design_distinct_reference_count": design_distinct,
        "full_reference_count": full_total,
        "full_distinct_reference_count": full_distinct,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("checkout", "original", "current", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    sys.path[:0] = [str(checkout / "src"), str(checkout / "re/automation")]
    original, first = audit(args.original, PINS[0], checkout)
    current, second = audit(args.current, PINS[1], checkout)
    require(
        Counter(row[0] for row in original) == EXPECTED, "original role counts differ"
    )
    new = [row for row in current if row[0] == "origin_front_feature_dependency"]
    require(
        [row for row in current if row not in new] == original,
        "original rows did not survive unchanged",
    )
    require(
        len(new) == 1 and new[0][9:] == [1, 1, 0], "unexpected current Origin contrast"
    )
    report = {
        "schema": "kit.research.solidworks.p03-reduced-intent-reference-audit.v1",
        "classification_counts": EXPECTED,
        "columns": COLUMNS,
        "original": first,
        "current": second,
        "original_row_count": len(original),
        "current_row_count": len(current),
        "scope": "neutral reference multiplicities; native and whole-source acceptance remain open",
        "current_origin_row": new[0],
    }
    prefix = json.dumps(report, indent=2, sort_keys=True)[:-2]
    body = ",\n".join(
        "    " + json.dumps(row, separators=(", ", ": ")) for row in original
    )
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(prefix + ',\n  "original_rows": [\n' + body + "\n  ]\n}\n")


if __name__ == "__main__":
    main()
