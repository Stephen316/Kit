"""Recommend a registered training pair without granting execution authority."""
import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AUTOMATION = ROOT / "re/automation"
sys.path[:0] = [str(AUTOMATION), str(AUTOMATION / "InferenceGrid/Authoring/Independent")]
from InferenceInputs import parse_metadata, read_file
from Investigator.Actions import validate
from Investigator.Storage import digest, read, record, reserve
from Investigator.Transport import projection_events, projection_launch, provider_dispatch, recommend, recommendation_request
from ParentContrasts import challenges, contrasts, rule_pins, score_pairs
from RegistryQualification import Clean, Require, WriteNew
from Supervisor import lock


def pinned(path, pin):
    raw = read_file(Path(path), 16 * 1024 * 1024)
    Require(digest(raw) == pin, "advice input changed")
    return parse_metadata(raw)


def history(cases, reports):
    names, inputs = {}, set()
    for evidence in reports:
        Require(evidence["scope"] == "training_only" and evidence["publication"] is False,
                "previous experiments require training evidence")
        for name, case in evidence["cases"].items():
            fingerprint = digest(case.get("inputs"))
            names.setdefault(name, set()).add((case["recipe_sha256"], fingerprint))
            inputs.add(fingerprint)

    def exclusion(item):
        source = cases[item["source_recipe"]]["inputs"]
        program = dict(item["program"])
        pin = program.pop("recipe_sha256")
        options = dict(source["options"], program=dict(source["options"]["program"], **program))
        fingerprint = digest(dict(source, options=options))
        prior = names.get(item["recipe"]["id"])
        if prior and prior != {(pin, fingerprint)}:
            return "conflicting_controls"
        if fingerprint in inputs:
            return "reported_controls"
        return "remaining_controls"

    return exclusion


def cap_summary(challenge, exclusion):
    summary = dict(stage="curve_suffix", capture_authorized=False, required_evidence=challenge["required_evidence"])
    pair = challenge.get("matched_pair")
    controls = pair["controls"] if pair else [challenge]
    groups = dict(reported_controls=[], conflicting_controls=[], remaining_controls=[])
    for control in controls:
        item = dict(control, source_recipe=challenge["source_recipe"])
        groups[exclusion(item)].append(control["recipe"]["id"])
    opposite = exclusion(challenge)
    if groups["reported_controls"] or groups["conflicting_controls"] or opposite != "remaining_controls":
        return dict(summary, **groups, opposite_cap=opposite, reason="review_training_history")
    summary["recipe"] = challenge["recipe"]["id"]
    if pair:
        summary["matched_pair"] = [
            dict(recipe=c["recipe"]["id"], registered_equivalents=c["registered_equivalents"])
            for c in controls]
        summary["reason"] = pair["reason"]
    return summary


def comparison_scope(documents, gaps, projection, challenge):
    """Find comparison controls without inferring an operation from an input edge."""
    fields = projection["candidate_rules"]["fields"]
    if not all(fields[key]["status"] == "candidate" for key in ("support", "curve_source")):
        return None
    unresolved = gaps["curve_suffix"].intersection(gaps.get("curve_operation", ()))
    sources = set()
    for path, entry in documents.items():
        if not path.lower().endswith(".sldprt") or not entry.get("strict") or entry["sha256"] not in unresolved:
            continue
        row = entry.get("relationships") or {}
        replay = row.get("neutral_replay") or {}
        if (replay.get("status") != "validated_copy" or replay.get("operation") != "unverified"
                or replay.get("curve_suffix") != "unread" or row.get("support_hold")
                or row.get("curve_hold") or row.get("plane_parent_hold")):
            continue
        edges = row["edges"]
        owners = [edge["evidence"]["source_id"] for edge in edges
                  if edge["field"] == "input_feature_ids" and edge["evidence"].get("suffix") == "unread"]
        if len(owners) == 1 and type(owners[0]) is int and sum(
                edge["field"] == "support_plane_id" and edge["evidence"]["profile_id"] == owners[0]
                for edge in edges) == 1:
            sources.add(entry["sha256"])
    if not sources:
        return None
    same = sources.intersection(challenge["sources"])
    return dict(basis="same_archive" if same == sources else "mixed" if same else "typed_edge_only",
                sources=sorted(sources), same_archive=sorted(same), typed_edge_only=sorted(sources - same),
                training_recipe=challenge["source_recipe"], operation="unverified",
                purpose="compare_target_selection", dispatch=False, capture_authorized=False)


def working_route(spec, revision, report, exclusion):
    from InferenceGrid.Authoring.WorkingFiles import Hash
    from InferenceGrid.Authoring.WorkingResume import Recover
    from WorkingRelationships import discovery

    Require(isinstance(spec, dict) and set(spec) == {"index", "sha256"}, "expected pinned working index")
    path = Path(spec["index"])
    Require(path.is_absolute() and path.resolve(strict=True) == path and path.name == "Documents.json",
            "expected original working index")
    index = pinned(path, spec["sha256"])
    reader = index["reader"]
    Require(index["state"] in ("held", "research") and index["verified_runner_revision"] == revision
            and reader["revision"] == report["reader_revision"], "working replay revision or state differs")
    documents = index["documents"]
    for source, entry in documents.items():
        if not (entry.get("strict") and entry.get("relationships") and source.lower().endswith(".sldprt")):
            continue
        folder = path.parent / digest(source.encode())
        Require(entry["source"] == source and Path(source).is_absolute() and entry["directory"] == folder.name
                and folder.resolve(strict=True) == folder, "working source or checkpoint redirected")
        checkpoint = folder / "StrictRead.json"
        Require(not checkpoint.is_symlink(), "redirected strict checkpoint")
        binding = parse_metadata(read_file(checkpoint, 16 * 1024 * 1024))["payload"]["binding"]
        expected = dict(source=source, sha256=entry["sha256"], reader=reader, runner=revision, search=binding["search"])
        metadata = Recover(folder, expected, Hash)
        Require(metadata and digest(metadata["relationships"]) == digest(entry["relationships"]),
                "working relationship checkpoint differs")
    review = discovery(documents, path.parent, reader["revision"], Hash)
    Require(not review["unavailable"] and digest(review) == digest(index["relationship_discovery"]),
            "working relationship ranking differs")
    gaps = {}
    for row in review["ranked"]:
        gaps.setdefault(row["stage"], set()).update(row["sources"])
    summary = dict(index_sha256=spec["sha256"], stages={k: len(v) for k, v in gaps.items()})
    if "curve_suffix" in gaps:
        from ParentContrasts import face_challenge, projection_review, projection_scores
        Require(report["support_rule_sha256"] == review["rule_sha256"], "working support rule differs")
        scores = projection_scores(report["cases"], list(contrasts(report["cases"])))
        Require(digest(scores) == digest(report["pair_scores"]), "working projection scores differ")
        projection = projection_review(report["cases"], scores)
        challenge = face_challenge(report["cases"], projection)
        Require(digest(challenge) == digest(report["face_challenge"]), "working face challenge differs")
        scope = comparison_scope(documents, gaps, projection, challenge) if challenge else None
        if scope:
            summary["comparison_scope"] = scope
        if challenge and (scope or gaps["curve_suffix"].intersection(challenge["sources"])):
            summary["held_experiment"] = cap_summary(challenge, exclusion)
    return gaps, summary


def options(report, exclusion, gaps):
    Require(report["scope"] == "training_only" and report["publication"] is False, "training report required")
    Require(all(report.get(k) == v for k, v in rule_pins().items()), "refresh the training comparison")
    cases = report["cases"]
    switches = list(contrasts(cases))
    proposals, skipped = challenges(cases, switches)
    Require(digest([switches, proposals, skipped]) == digest([
        report["switches"], report["challenges"], report["skipped_challenges"]]),
        "contrast report differs from current registry replay")
    choices, plans = {}, {}
    for switch in switches:
        if switch["outcome"] != "missed_switch" or switch["also_changed_parents"]:
            continue
        rows = [item for item in proposals.values() if item["status"] == "registered_training"
                and all(item[k] == switch[k] for k in ("cases", "input_path", "owner"))]
        if len(rows) != 2 or {r["source_recipe"] for r in rows} != set(switch["cases"]):
            continue
        if any(r["recipe"]["member"] != "InsertProjectedSketch2" for r in rows):
            continue
        pair = [r["registry_plan"] for r in rows]
        if any(exclusion(item) != "remaining_controls" for item in rows):
            continue
        score, = score_pairs(cases, [switch["cases"]])
        Require(score["owner"] == switch["owner"] and score in report["pair_scores"],
                "projection edge score differs from replay")
        if score["status"] == "matched":
            continue
        stage = {"curve_source": "curve", "support": "support", "plane_parent": "plane_parent"}[score["field"]]
        if gaps is not None:
            if not any(row[0] in gaps.get(stage, ()) for name in switch["cases"]
                       for row in cases[name]["saves"].values()):
                continue
        key = digest(pair)
        Require(key not in plans, "ambiguous experiment pair")
        plans[key] = pair
        choices[key] = dict(edge="source" if stage == "curve" else stage,
                            missing=[len(row["missing"]) for row in switch["parent_differences"]],
                            extra=[len(row["extra"]) for row in switch["parent_differences"]],
                            unresolved=sum(row["unresolved"] for row in switch["parent_differences"]),
                            inherited_changes=sum(switch["owner"] in s["also_changed_parents"]
                                                  for s in switches if s["cases"] == switch["cases"]))
    Require(len(plans) <= 16, "advice accepts at most sixteen eligible pairs")
    return {"choices": choices}, plans


def reservation_pin(shared, authorization, charge):
    key = digest(authorization)
    journal_path = shared / "Authorizations" / (key + ".json")
    Require(journal_path.resolve(strict=True) == journal_path and journal_path.is_file(),
            "redirected authorization journal")
    journal = read(journal_path)
    number = charge["charge"]
    prior = journal["prior_charges"]
    Require(type(charge["schema"]) is int and charge["schema"] == 1
            and charge["kind"] == "research_agent_decision"
            and charge["authorization_sha256"] == key and digest(journal["authorization"]) == key
            and type(number) is int and type(prior) is int
            and 0 <= prior < number <= authorization["total_calls"], "invalid advice reservation")
    datetime.fromisoformat(journal["recorded_at"])
    datetime.fromisoformat(charge["reserved_at"])
    fields = ("schema", "kind", "charge", "authorization_sha256", "reserved_at")
    return digest(dict(reservation={name: charge[name] for name in fields}, journal=journal))


def run(args):
    config = pinned(args.config, args.config_sha256)
    Require(set(config) - {"prior_reports", "provider", "working"} == {"schema", "controller_revision", "report", "report_sha256",
                            "shared_ledger", "authorization"} and type(config["schema"]) is int
            and config["schema"] == 1, "invalid projection advice configuration")
    prior = config.get("prior_reports", {})
    Require(isinstance(prior, dict) and all(Path(key).is_absolute() for key in prior),
            "expected pinned prior training reports")
    shared = Path(config["shared_ledger"])
    Require(shared.is_absolute() and Path(config["report"]).is_absolute(), "absolute evidence paths required")
    shared = shared.resolve()
    Require(not args.output.resolve().is_relative_to(shared) and (args.supervisor or not args.output.exists())
            and not args.output.is_symlink(), "use an unused output outside the ledger")

    if args.replay_only:
        Require(args.supervisor and args.output.is_file(), "missing supervised advice output")

    def publish(value):
        if route is not None:
            value["working"] = route
        if args.replay_only or (args.supervisor and args.output.exists()):
            Require(digest(read(args.output)) == digest(value), "recovered recommendation differs")
        else:
            WriteNew(args.output, value)

    def stopped():
        roots = [shared]
        if args.supervisor:
            if args.output.with_suffix(".stop").exists():
                return True
            guard = args.supervisor.parent
            settings = pinned(args.supervisor, args.supervisor_sha256)
            Require(settings["projection_advice_sha256"] == args.config_sha256
                    and settings["revision"] == config["controller_revision"]
                    and config["authorization"]["mode"] == "limited",
                    "expected an approved bounded supervisor decision")
            pinned(guard / "Status.json", settings["snapshot"])
            roots.append(guard)
        return any((root / name).exists() for root in roots for name in ("Stop.json", "Pause.json"))

    def check():
        Require(not stopped(), "advice paused")
        Clean(ROOT, config["controller_revision"])
        pinned(args.config, args.config_sha256)
        report = pinned(config["report"], config["report_sha256"])
        reports = [report, *(pinned(path, pin) for path, pin in prior.items())]
        exclusion = history(report["cases"], reports)
        gaps, route = (working_route(config["working"], config["controller_revision"], report, exclusion)
                       if "working" in config else (None, None))
        context, plans = options(report, exclusion, gaps)
        return context, plans, route

    context, plans, route = check()
    if len(plans) < 2:
        Require(check() == (context, plans, route), "advice context changed")
        publish(dict(status="recommended" if plans else "held", dispatch=False,
                                   response=None, plans=next(iter(plans.values()), []), charge=None,
                                   reason="single_eligible_pair" if plans else "no_eligible_pairs",
                                   config_sha256=args.config_sha256, report_sha256=config["report_sha256"],
                                   controller_revision=config["controller_revision"], native_acceptance="not_established"))
        return
    provider = config.get("provider")
    Require(isinstance(provider, dict), "multiple pairs require an approved provider")
    request, schema = recommendation_request(context)
    folder = shared / "ProjectionAdvice" / digest(context)
    Require(folder.resolve() == folder, "redirected decision folder")
    shared.mkdir(parents=True, exist_ok=True)
    owner = lock(shared / "ProjectionAdvice.lock")
    try:
        authorization = config["authorization"]
        Require(authorization["mode"] == "limited" and type(authorization["total_calls"]) is int
                and authorization["total_calls"] > 0, "bounded advice authorization required")
        binding = dict(report_sha256=config["report_sha256"], controller_revision=config["controller_revision"],
                       config_sha256=args.config_sha256)
        if not (folder / "Request.json").exists():
            Require(not args.replay_only and not folder.exists() and not args.output.exists(), "incomplete advice ledger")
            projection_launch(folder, provider)
            number = reserve(shared, folder, authorization, stopped)
            charge = read(folder / "Request.json")
            Require(charge["charge"] == number, "advice reservation changed")
            record(folder / "Binding.json", dict(binding, reservation_sha256=reservation_pin(shared, authorization, charge)))
            Require(check() == (context, plans, route), "advice changed after reservation")
            recommend(folder, context, "gpt-6.1-terra", "low", provider)
        charge = read(folder / "Request.json")
        expected = dict(binding, reservation_sha256=reservation_pin(shared, authorization, charge))
        Require(digest(read(folder / "Binding.json")) == digest(expected), "advice binding changed")
        Require((folder / "Response.json").exists(), "interrupted decision requires reconciliation")
        projection_launch(folder, provider)
        dispatch = provider_dispatch(folder, str(Path(provider["path"])), "gpt-6.1-terra", "low", projection=True)
        Require(charge["authorization_sha256"] == digest(authorization)
                and charge.get("provider") == provider
                and digest(read(folder / "ProviderDispatch.json")) == digest(dispatch)
                and charge.get("service_tier") == dispatch["service_tier"]
                and charge.get("fast_mode") is dispatch["fast_mode"]
                and (charge["model"], charge["effort"]) == ("gpt-6.1-terra", "low")
                and pinned(folder / "Input.json", charge["input_sha256"]) == request
                and pinned(folder / "Schema.json", charge["schema_sha256"]) == schema,
                "saved advice request differs")
        response = validate(read(folder / "Response.json"), schema)
        Require(response == read(folder / "RawResponse.json", 1024 * 1024), "saved advice changed")
        Require(digest(charge.get("events")) == digest(projection_events(folder, response)),
                "saved projection events changed")
        choice = response["choice"]
        Require(response["reason"] in ({"insufficient_evidence"} if choice == "hold" else
                {"separate_creation_order", "isolate_" + context["choices"][choice]["edge"]}),
                "advisor reason conflicts with selection")
        Require(check() == (context, plans, route), "advice context changed")
        publish(dict(status="held" if choice == "hold" else "recommended",
                                   response=response, plans=plans.get(choice, []), charge=charge["charge"],
                                   config_sha256=args.config_sha256, report_sha256=config["report_sha256"],
                                   controller_revision=config["controller_revision"], dispatch=False,
                                   native_acceptance="not_established"))
    finally:
        os.close(owner)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--config-sha256", required=True)
    parser.add_argument("--supervisor", type=Path)
    parser.add_argument("--supervisor-sha256")
    parser.add_argument("--replay-only", action="store_true")
    args = parser.parse_args()
    if args.supervisor:
        owner = lock(args.output.with_suffix(".lock"))
        try:
            run(args)
        finally:
            os.close(owner)
    else:
        run(args)
