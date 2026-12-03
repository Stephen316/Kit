"""Reproduce the two direct span receipts from sealed native captures without editing them."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


REQUEST = "3399bc6e6fbc25a3ca43ff79b03954d516537b8c942c39bc95c494dd46e5cd5a"
PINS = {
    "Blue": (
        "4eb1d768c4e62294c10676c3bfbcdcb04118b6d70fda562ae2d053af6887fcc1",
        "a9744aeebb6273a2fc4d34ae019b6ec62cdd0e46076cb5e131c111da1d014dd4",
        "discovery",
    ),
    "Green": (
        "c0d552ada9ec6fb64bd22c3a47e7e9ee85d61f297847b880c3491d668a1e14a2",
        "9e4c7fbb3c2a09b8627893a1e0a626016c5819ac918bfdaf02dc55b67da36350",
        "sealed_holdout",
    ),
}
KINDS = ("NativeStage", "Task", "Dispatch", "Transport")
PHASES = ("Candidate", "ReopenEdited", "ReopenRestored")
STAGES = ("ControlBefore", *(f"Probe{role}{phase}" for role in (1, 2) for phase in PHASES), "ControlAfter")


def digest(raw):
    return sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read(path, pin=None):
    raw = path.read_bytes()
    if pin is not None and digest(raw) != pin:
        raise ValueError(f"{path.name} differs from its frozen SHA-256")
    return raw


def collect_stages(root, summary, candidate, build, executable):
    rows = summary["native_stages"]
    native_names = [name.replace("Probe1", "ProbeD1").replace("Probe2", "ProbeD3") for name in STAGES]
    assert [row["phase"] for row in rows] == native_names
    before = 0
    jobs = set()
    births = set()
    bound, dispatch_pins = {}, {}
    for canonical, row in zip(STAGES, rows, strict=True):
        native = row["phase"]
        folder = root / native
        assert row["native_status"] == "passed" and row["all_reviewed_live_gates"] is True
        raw = {
            "NativeStage": read(folder / "NativeStage.json", row["native_stage_sha256"]),
            "Dispatch": read(folder / "Dispatch.json", row["dispatch_sha256"]),
            "Transport": read(folder / "Transport.json", row["transport_sha256"]),
        }
        pins = {kind: json.loads(data) for kind, data in raw.items()}
        stage, dispatch, transport = (pins[kind] for kind in ("NativeStage", "Dispatch", "Transport"))
        raw["Task"] = read(folder / "Task.json", dispatch["task_sha256"])
        task = json.loads(raw["Task"])
        assert task["stage"] == stage["stage"] == native and stage["status"] == "passed"
        assert task["build"] == stage["application_build"] == build and task["case"] == stage["case"]
        assert stage["archives"] == row["archives"] and stage["documents_before"] == stage["documents_after"] == 0
        submitted = row["submitted_archive_sha256"]
        assert stage["input_sha256"] == task["sha256"] == dispatch["source_sha256"] == submitted
        if canonical.endswith("Candidate"):
            assert submitted == candidate
        elif "Reopen" in canonical:
            stem, suffix = canonical.split("Reopen")
            assert submitted == digest(bound[f"{stem}{suffix}.f3d"])
        else:
            assert submitted is None and row["strict_saved_control_exact"] is True
        assert dispatch["fusion_executable_sha256"] == executable
        assert transport["job"] == dispatch["job"] and transport["pid"] == stage["pid"]
        assert transport["status"] == "completed" and transport["native_status"] == "passed"
        assert transport["stage_sha256"] == digest(raw["NativeStage"])
        birth = transport["process_creation_filetime"]
        observed = transport["terminal_observed_utc_ns"]
        assert before < dispatch["submitted_utc_ns"] <= (birth - 116444736000000000) * 100 < observed
        assert birth not in births and dispatch["job"] not in jobs
        before = observed
        births.add(birth)
        jobs.add(dispatch["job"])
        expected_exports = {"Control.f3d"} if canonical.startswith("Control") else (
            {"Edited.f3d", "Restored.f3d"} if canonical.endswith("Candidate") else set()
        )
        assert set(row["archives"]) == expected_exports
        exports = {name: read(folder / name, sha) for name, sha in row["archives"].items()}
        checked = {"NativeStage.json": raw["NativeStage"], **exports}
        assert sorted((item["name"], item["size"], item["sha256"]) for item in transport["artifacts"]) == sorted(
            (name, len(data), digest(data)) for name, data in checked.items()
        )
        for name, data in exports.items():
            outer = f"{canonical}.f3d" if canonical.startswith("Control") else (
                canonical.removesuffix("Candidate") + name
            )
            bound[outer] = data
        bound.update({f"{canonical}-{kind}.json": raw[kind] for kind in KINDS})
        dispatch_pins[canonical] = {key: dispatch[key] for key in ("task_sha256", "invocation_sha256")}
    cases = {json.loads(bound[f"{name}-Task.json"])["case"] for name in STAGES}
    native_case, = cases
    return bound, dispatch_pins, native_case


def pack(args, case_label, approval):
    from interchange import CadDocument
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import KSpanArtifacts

    plan_pin, summary_pin, case_key = PINS[case_label]
    plan = json.loads(read(args.native / f"FusionRoleControl{case_label}V2Runner" / f"{case_label}V2ExecutionPlan.json", plan_pin))
    stage_root = args.native / f"FusionRoleControl{case_label}V2Native"
    summary = json.loads(read(stage_root / f"{case_label}V2NativeSummary.json", summary_pin))
    assert summary["full_scoped_native_" + case_label.lower() + "_bracket"] is True and summary["error"] is None
    assert summary["independent_control_active_finishes_agree"] is True and summary["slots_idle"] is True
    assert summary["public_conversion_qualified"] is False
    assert plan["approved_retry_request_sha256"] == summary["approved_request_sha256"] == REQUEST
    assert summary["execution_plan_sha256"] == plan_pin
    row = approval[case_key]
    case = row["case"]
    source = read(args.inputs / f"{case}.json", row["model_sha256"])
    candidate = read(args.inputs / f"{case}.f3d", row["candidate_sha256"])
    assert len(candidate) == row["candidate_bytes"]
    model_sha = digest(CadDocument.from_json(source.decode()).to_json(indent=None).encode("utf-8"))
    assert model_sha == row["compact_model_sha256"]
    assert digest(candidate) == summary["original_candidate_archive_sha256"]
    build = plan["application_build"]
    executable = plan["application_executable_sha256"]
    artifacts, dispatch, native_case = collect_stages(stage_root, summary, digest(candidate), build, executable)
    intake = {
        "schema": "fusion-span-native-intake-v2", "case": native_case,
        "model_sha256": model_sha, "candidate_sha256": digest(candidate),
        "sdk_revision": summary["exact_native_reviewer_revision"],
        "producer_revision": plan["producer_revision"], "application_build": build,
        "executable_sha256": executable, "probes": row["independent_matching_control"]["probes"],
        "dispatch": dispatch, "native_owner": "fusion-native-oracle", "approved_request_sha256": REQUEST,
        "execution_plan_sha256": plan_pin, "native_summary_sha256": summary_pin,
    }
    artifacts["Intake.json"] = encoded(intake)
    assert set(artifacts) == set(KSpanArtifacts)
    receipt = encoded({
        "schema": "fusion-span-native-proof-v2", "model_sha256": model_sha,
        "candidate_sha256": digest(candidate),
        "artifacts": {name: digest(raw) for name, raw in artifacts.items()},
    })
    directory = args.output / case
    evidence = directory / "Evidence"
    evidence.mkdir(parents=True)
    for name, payload in artifacts.items():
        (evidence / name).write_bytes(payload)
    for name, payload in (("Source.json", source), ("Candidate.f3d", candidate), ("Receipt.json", receipt)):
        (directory / name).write_bytes(payload)
    return {"case": case, "receipt_sha256": digest(receipt), "intake_sha256": digest(artifacts["Intake.json"]),
            "source_sha256": digest(source), "candidate_sha256": digest(candidate),
            "native_summary_sha256": summary_pin, "native_artifacts": len(artifacts),
            "publication_qualified": False}


def run(args):
    revision = subprocess.check_output(["git", "-C", str(args.sdk), "rev-parse", "HEAD"], text=True).strip()
    assert revision == args.sdk_revision, revision
    sys.path.insert(0, str(args.sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(args.sdk / "src")
    approval = json.loads(read(args.request, REQUEST))
    assert approval["native_owner_only"] is True and approval["publication_qualified"] is False
    args.output.mkdir()
    return {"sdk_revision": revision, "cases": [pack(args, case, approval) for case in PINS]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sdk", "native", "inputs", "request", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--sdk-revision", required=True)
    sys.stdout.buffer.write(encoded(run(parser.parse_args())))
