"""Audit field coverage in a pinned, already disclosed projection score."""
import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ScoreProjection import Digest, Load, Require, WriteNew, projection_review, score_pairs
from ParentContrasts import nested_evidence
from Records import digest


def check_cases(record, cases):
    names = [name for pair in record["pairs"] for name in pair]
    Require(len(record["pairs"]) == 2 and all(len(pair) == 2 for pair in record["pairs"])
            and len(set(names)) == 4 and set(names) == cases.keys() == record["programs"].keys(),
            "expected two disjoint reserved pairs")
    training = record["training"]
    seen = set(training["tokens"])
    observations = 0
    for name, case in cases.items():
        program = case["inputs"]["options"]["program"].copy()
        Require(case["inputs"]["recipe"] == name and case["application_build"] == training["application_build"]
                and re.fullmatch("[0-9a-f]{64}", program.pop("recipe_sha256"))
                and program.pop("edits") == [] and program.pop("variants") == []
                and Digest(program) == record["programs"][name], "case differs from frozen program or build")
        files = {f"{name}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b")}
        Require(files == case["archives"].keys() == case["typed_traces"].keys(), "repeat save roster differs")
        planes = {s["name"]: s["from"] for s in program["operation"]["setup"] if s["kind"] == "plane"}
        for file, pin in case["archives"].items():
            token = "archive:" + pin
            Require(re.fullmatch("[0-9a-f]{64}", pin) and token not in seen, "invalid or repeated archive")
            seen.add(token)
            trace = case["typed_traces"][file]
            if nested_evidence(trace, planes):
                observations += sum(row["matches_native"] is True and case["native"].get(k) == [row["parent"]]
                                    for k, row in trace.get("nested_planes", {}).items())
    return observations


def audit(score, owner):
    record = score["frozen"]
    completion = owner["completion"]
    Require(score["scope"] == "reserved_comparison" and score["publication"] is False
            and score["native_acceptance"] == "not_established" and record["projection_version"] == 7
            and digest(record) == score["baseline"] == owner["admission"]["baseline"]
            and Digest(completion) == Digest(score["completion"]) and completion["state"] == "completed"
            and all(type(completion[k]) is int and completion[k] == 1 for k in ("generation", "attempts")),
            "expected a completed, single-attempt research comparison")
    cases = score["cases"]
    observations = check_cases(record, cases)
    scores = score_pairs(cases, record["pairs"])
    review = projection_review(cases, scores)
    training = record["training"]
    originals = training["originals"]
    replay = dict(status="matched_frozen_controls", scope="exposed_projection_inputs",
                  training_sha256=Digest(training), saves=len(originals),
                  recipes=len({row["case"] for row in originals.values()}),
                  recovered_input_lists=sum(len(row["recovered"]) for row in originals.values()),
                  preserved_input_lists=sum(len(row["preserved"]) for row in originals.values()))
    rules = review["candidate_rules"]
    Require(Digest(scores) == Digest(score["pair_scores"]) and Digest(review) == Digest(score["projection_review"])
            and review["cases"].keys() == cases.keys() and rules["archive_scopes"] == training["archive_scopes"]
            and originals and Digest(replay) == Digest(score["original_replay"]), "score or regression differs")
    fields = {}
    for field in ("support", "curve_source", "plane_parent"):
        pairs = [p for p in review["pairs"] if p["field"] == field]
        fields[field] = dict(pairs=pairs, switch_status=review["fields"].get(field, "untested"),
                             rule_status=rules["fields"][field]["status"] if pairs else "untested")
    return dict(scope="disclosed_projection_audit", owner_sha256=score["owner_sha256"], baseline=score["baseline"],
                reader_revision=record["reader_revision"], support_rule_sha256=record["support_rule_sha256"],
                source_pins=score["source_pins"], application_build=training["application_build"],
                archive_scopes=training["archive_scopes"], original_replay=replay,
                comparison=review["status"], fields=fields, matched_nested_links_across_saves=observations,
                direct_curve_to_plane=review["direct_plane_reference"],
                held_cases=sorted(k for k, v in review["cases"].items() if v["status"] != "matched"),
                remaining_graph_differences={k: sorted(v["remaining_graph_differences"])
                                             for k, v in review["cases"].items()},
                publication=False, capture_authorized=False, independently_verified=False,
                native_acceptance="not_established")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("score", "owner", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--score-sha256", required=True)
    parser.add_argument("--owner-sha256", required=True)
    args = parser.parse_args()
    score = Load(args.score, args.score_sha256)
    Require(score["owner_sha256"] == args.owner_sha256, "different owner pin")
    result = audit(score, Load(args.owner, args.owner_sha256))
    WriteNew(args.output, dict(score_sha256=args.score_sha256, **result))


if __name__ == "__main__":
    main()
