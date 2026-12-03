import argparse
from copy import deepcopy
import json
from pathlib import Path

from Custody import child, digest, invocation_digest, pinned, raw_stage, read, require
from Models import cylinder, indexed, raw_body, validate_request
from Sdk import read_sdk, select_runtime


def audit_case(case, row, samples, raw, plan, progress, scripts, seen):
    name = case["case"]
    root = child(raw, name)
    source = pinned(case["source"])
    candidate = pinned(case["candidate"])
    expected = read(pinned(case["native_expected"]))
    source_sample = samples[case["source"]["sha256"]]
    require(case["source"]["sha256"] == row["source_sha256"] == row["expected_source_sha256"]
            and case["candidate"]["sha256"] == row["candidate_sha256"],
            "source or candidate differs from the generation receipt")
    require(source_sample["file"] == row["source"] and source.as_posix().endswith(row["source"]),
            "source path differs from the campaign")
    require(case["native_expected"]["sha256"] == row["artifacts"]["NativeExpected.json"],
            "candidate expectations differ from the generation receipt")
    for filename, hash_value in row["artifacts"].items():
        require(digest(child(candidate.parent, filename)) == hash_value,
                f"generation artifact changed: {filename}")
    for key in ("control_before", "control_after"):
        control = case[key]
        pinned(control)
        require(control["expected"] == samples[control["sha256"]]["observed"],
                f"{key}: control expectation is unbound")
    require(len({case["control_before"]["sha256"], case["control_after"]["sha256"],
                 case["source"]["sha256"], case["candidate"]["sha256"]}) == 4,
            "candidate, original and health controls must use independent archive bytes")
    edit_expectations = validate_request(case, row, source_sample, expected)
    source_expectation = deepcopy(source_sample["observed"])
    source_expectation["bodies"] = [cylinder(source_expectation, source_expectation, case["mode"])]
    candidate_observation = deepcopy(expected)
    candidate_observation["bodies"] = [cylinder(source_expectation, expected, case["mode"])]
    source_graph = read_sdk(source, source_expectation, case["mode"])
    require(read_sdk(candidate, expected, case["mode"]) == source_graph,
            "candidate alters the strict source feature or material graph")
    if name not in progress["cases"]:
        return {"status": "pending", "reason": "native case not finalized",
                "offline_expectations_checked": True}
    finalized = progress["cases"][name]
    require(not (finalized.get("error") or finalized.get("control_after_error")),
            f"native transport failed: {finalized.get('error') or finalized.get('control_after_error')}")
    custody = {}
    executable = progress["fusion_executable_sha256"]
    build = plan["fusion_required_build"]

    def stage(directory, label, reference, dispatch_expected, observations, probe=None):
        invocation_hashes = {
            invocation_digest(script, mode, name, label, build, executable,
                              reference, dispatch_expected, probe): (mode, source_sha)
            for mode, script, source_sha in scripts
        }
        state, witness = raw_stage(directory, name, label, build, executable, reference,
                                   invocation_hashes, seen)
        require(set(state["observations"]) == set(observations),
                f"{label}: missing or unexpected observations")
        materials = []
        for key, snapshot in observations.items():
            peer = raw_body(state["observations"][key], snapshot, source_graph["ids"], label + "/" + key)
            materials.append(peer)
        require(all(peer == materials[0] for peer in materials),
                f"{label}: edits changed material, appearance, sketches or feature types")
        custody[directory.relative_to(root).as_posix()] = witness
        witness["observations"] = {key: {"bodies": value["bodies"], "parameters": value["parameters"]}
                                   for key, value in state["observations"].items()}
        return state, materials[0]

    closing = finalized.get("closing_stage", "ControlAfter")
    require(closing in ("ControlAfter", "ControlAfterRecovery"), "invalid closing control stage")
    require((closing == "ControlAfterRecovery") == ("historical_trailing_control" in finalized),
            "recovery closure and historical control do not agree")
    controls = []
    for label, status_key, key in (("ControlBefore", "ControlBefore", "control_before"),
                                   (closing, "ControlAfter", "control_after")):
        control = case[key]
        require(finalized["stages"].get(status_key) == "passed",
                f"{label}: finalized stage did not pass")
        control_geometry = deepcopy(control["expected"])
        for body in control_geometry["bodies"]:
            body["center_cm"] = [(left + right) / 2 for left, right in
                                 zip(body["min_cm"], body["max_cm"], strict=True)]
        _, peer = stage(root / label, label, control["sha256"], control["expected"],
                        {"opened": control_geometry, "rebuilt": control_geometry})
        controls.append(peer)
    require(controls[0] == controls[1], "bracketing controls differ")
    if closing == "ControlAfterRecovery":
        require(finalized["historical_trailing_control"] == "passed", "original trailing control is missing")
        _, historical_peer = stage(root / "ControlAfter", "ControlAfter", control["sha256"],
                                  control["expected"], {"opened": control_geometry, "rebuilt": control_geometry})
        require(historical_peer == controls[0] and
                custody["ControlAfter"]["result_retained_utc_ns"] < custody[closing]["submitted_utc_ns"],
                "historical trailing control differs or overlaps recovery closure")
        custody["ControlAfter"]["historical_only"] = True

    chronology = ["ControlBefore"]
    for index, (probe, edited) in enumerate(zip(case["independent_probes"], edit_expectations, strict=True), 1):
        state = finalized["probes"].get(probe["parameter_name"], {})
        for label in ("Candidate", "ReopenEdited", "ReopenRestored"):
            require(state.get(label) == "passed", f"probe {index}: {label} did not pass")
        folder = root / f"Probe{index}"
        initial = {"opened": candidate_observation, "rebuilt": candidate_observation,
                   "edited": edited, "restored": candidate_observation}
        record, baseline_peer = stage(folder / "Candidate", "Candidate", case["candidate"]["sha256"],
                                      expected, initial, probe)
        chronology.append(f"Probe{index}/Candidate")
        require(record["probe"] == probe["parameter_name"], "native edit probe name differs")
        require(baseline_peer["body"] == controls[0]["body"], "candidate material differs from healthy controls")
        require(set(record["archives"]) == {"Edited.f3d", "Restored.f3d"}
                and len(set(record["archives"].values())) == 2, "edited and restored archives are not distinct")
        dispatched_edit = deepcopy(edited)
        dispatched_edit["bodies"] = [probe["edit"]["expected_body"]]
        for label, snapshot, dispatched in (("Edited", edited, dispatched_edit),
                                            ("Restored", candidate_observation, expected)):
            filename = label + ".f3d"
            save = folder / "Candidate" / filename
            reopened, peer = stage(folder / ("Reopen" + label), "Reopen" + label,
                                   record["archives"][filename], dispatched,
                                   {"opened": snapshot, "rebuilt": snapshot})
            chronology.append(f"Probe{index}/Reopen{label}")
            require(reopened["probe"] is None and peer == baseline_peer,
                    f"{label}: reopened inventory or material changes")
            require(read_sdk(save, snapshot, case["mode"]) == source_graph,
                    f"{label}: SDK reread changes source feature or material graph")
    chronology.append(closing)
    for previous, following in zip(chronology, chronology[1:]):
        require(custody[previous]["result_retained_utc_ns"] < custody[following]["submitted_utc_ns"],
                f"native stage custody does not bracket {previous} before {following}")
    return {"status": "verified_evidence", "stages": custody, "independent_probes": len(edit_expectations),
            "closing_control": closing, "completed_stage_sequence": chronology}


def run(args):
    raw = args.raw.resolve()
    select_runtime(args.sdk.resolve(), args.sdk_revision)
    plan = read(args.intake)
    progress = read(raw / "Progress.json")
    stage_source = raw / "MeasureStage.py"
    packet_sha = digest(args.intake)
    require(progress["packet_sha256"] == packet_sha, "progress uses a different intake packet")
    require(progress["stage_source_sha256"] == digest(stage_source),
            "native measurement source hash differs")
    stage_scripts = [("original", stage_source.read_text(encoding="utf-8-sig"),
                      progress["stage_source_sha256"])]
    if "current_stage_source_sha256" in progress:
        numeric_source = raw / "MeasureStageNumeric.py"
        require(progress["current_stage_source_sha256"] == digest(numeric_source),
                "resumed native measurement source hash differs")
        stage_scripts.append(("numeric", numeric_source.read_text(encoding="utf-8-sig"),
                              progress["current_stage_source_sha256"]))
    manifest_path = pinned(plan["source_manifest"])
    generation = read(pinned(plan["generation_receipt"]))
    manifest = read(manifest_path)
    require(generation["manifest_sha256"] == digest(manifest_path)
            and generation["source_revision"] == plan["sdk_revision"]
            and manifest["application_version"] == plan["fusion_required_build"],
            "producer receipt, application build or source manifest differs")
    cases = indexed(plan["candidates"], "case")
    rows = indexed(generation["rows"], "case")
    samples = indexed(manifest["samples"], "sha256")
    require(cases.keys() == rows.keys() and len(cases) == plan["case_count"], "candidate inventory differs")
    selected = args.case or list(cases)
    require(len(set(selected)) == len(selected) and set(selected) <= cases.keys(), "unknown or duplicate case")
    seen = {"pids": {}, "jobs": set()}
    outcomes = {}
    for name in selected:
        try:
            outcomes[name] = audit_case(cases[name], rows[name], samples, raw, plan,
                                        progress, stage_scripts, seen)
        except FileNotFoundError as error:
            outcomes[name] = {"status": "refused", "reason": f"missing evidence: {Path(error.filename).name}"}
        except (ValueError, KeyError, TypeError, IndexError, AttributeError) as error:
            outcomes[name] = {"status": "refused", "reason": str(error)}
    reports = {"packet_sha256": packet_sha, "verification_sdk_revision": args.sdk_revision,
               "producer_sdk_revision": plan["sdk_revision"], "producer_commit": plan["producer_commit"],
               "fusion_build": plan["fusion_required_build"],
               "fusion_executable_sha256": progress["fusion_executable_sha256"],
               "cases": outcomes, "packet_case_count": len(cases),
               "publication_review_required": True, "native_qualification": False}
    print(json.dumps(reports, indent=2, allow_nan=False))
    statuses = {value["status"] for value in outcomes.values()}
    return 1 if "refused" in statuses else 3 if "pending" in statuses else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit finalized Fusion span evidence without running Fusion.")
    parser.add_argument("intake", type=Path)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--sdk-revision", required=True)
    parser.add_argument("--case", action="append", default=[])
    raise SystemExit(run(parser.parse_args()))
