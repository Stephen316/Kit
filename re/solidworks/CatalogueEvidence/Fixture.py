import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from Replay import ROOT, prepare_session


def probe(directory, fault):
    directory.mkdir()
    store = directory / "Store"
    objects = store / "objects"
    objects.mkdir(parents=True)
    source = subprocess.check_output(
        [
            "git",
            "show",
            "HEAD:re/automation/PairedCaptures/P03/solidworks-db1390476325/P03-solidworks-baseline-a.SLDPRT",
        ],
        cwd=ROOT,
    )
    name = "Control.SLDPRT"
    member = {"sha256": hashlib.sha256(source).hexdigest(), "size_bytes": len(source)}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        bundle.writestr(name, source)
    bundle_raw = buffer.getvalue()
    case = {"recipe": "contract-fixture-only"}
    observed = {
        "feature_tree": [
            {
                "name": "BlindBoss",
                "operation": {"kind": "extrude", "end1": 0, "depth1_m": 0.01},
            }
        ],
        "sketches": [],
        "body_count": None,
        "volume_mm3": None,
    }
    report = {
        "fixture_only": True,
        "application": "solidworks",
        "case": case,
        "verification_mode": "document_reopen",
        "archives": [{"file": name, **member}],
        "measurements": {"observations": {"reopened_files": {name: observed}}},
    }
    if fault == "depth":
        observed["feature_tree"][0]["operation"]["depth1_m"] = 0.02
    if fault == "ambiguous":
        observed["feature_tree"].append(observed["feature_tree"][0])
    if fault == "case":
        report["case"] = {"recipe": "foreign"}
    if fault == "source":
        report["archives"][0]["sha256"] = "0" * 64
    if fault == "observation":
        report["measurements"]["observations"]["reopened_files"] = {}
    if fault == "duplicate":
        report = {"cases": [report, report]}
    if fault == "oversize":
        report["padding"] = "x" * (16 * 1024 * 1024)
    if fault == "complexity":
        report["padding"] = [0] * 200001
    if fault in {"missing_mode", "fresh_process"}:
        report["verification_mode"] = "fresh_process"
    report_raw = json.dumps(report).encode()
    report_pin = publish(objects, report_raw)
    bundle_pin = publish(objects, bundle_raw)
    artifact = {"sha256": report_pin, "size_bytes": len(report_raw)}
    if fault == "artifact":
        artifact["sha256"] = "0" * 64
    records = {
        "application": "solidworks",
        "case": case,
        "archives": {name: member},
        "native_verified": False,
        "verification_mode": "document_reopen",
        "fixture_only": True,
    }
    if fault == "mode":
        records["verification_mode"] = "fresh_process"
    if fault in {"missing_mode", "fresh_process"}:
        records["native_verified"] = True
        records["verification_mode"] = "fresh_process"
    if fault == "missing_mode":
        records.pop("verification_mode")
    accepted = {
        "session_version": 1,
        "receipt": {"job_id": "contract-fixture"},
        "result": {"outcome": "completed", "records": records},
        "output_artifacts": {
            "report": artifact,
            "bundle": {"sha256": bundle_pin, "size_bytes": len(bundle_raw)},
        },
    }
    capture_pin = publish(objects, json.dumps(accepted).encode())
    session = directory / "Session"
    prepare_session(
        session, accepted, capture_pin, "0" * 64, "bundle", report_pin, store
    )
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "re/automation/InferenceGrid/Authoring/DecodeWorker.py"),
            str(session),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if fault in {"normal", "depth", "ambiguous", "missing_mode", "fresh_process"}:
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        decoded = json.loads((session / "result.json").read_bytes())
        sample = decoded["records"]["samples"][0]
        native = sample["native_source_evidence"]
        if (
            native is None
            or native["independent"] is not (fault == "fresh_process")
            or native["report_sha256"] != report_pin
        ):
            raise ValueError("fixture observation identity or independence changed")
        if (
            sample["portable_complete"] is not False
            or sample["native_acceptance"] != "not_established"
        ):
            raise ValueError("fixture evidence promoted portable acceptance")
        if fault == "normal" and not any(
            row["scope"] == "primary_extrusion_depth_only"
            and row["status"] == "matched"
            for row in native["comparisons"]
        ):
            raise ValueError("fixture primary depth witness was not compared")
        if fault == "depth" and not any(
            row["reason"] == "native_source_comparison_mismatch"
            for row in sample["unresolved"]
        ):
            raise ValueError("fixture primary depth mismatch was not retained")
        if fault == "ambiguous" and not any(
            row["reason"] == "native_source_comparison_ambiguous_name"
            for row in sample["unresolved"]
        ):
            raise ValueError("fixture ambiguous native name was not retained")
        unavailable = any(
            row["reason"] == "independent_source_inventory_unavailable"
            for row in sample["unresolved"]
        )
        if unavailable is (fault == "fresh_process"):
            raise ValueError("fixture evidence independence gap differs")
    elif result.returncode == 0 or (session / "result.json").exists():
        raise ValueError("invalid native evidence was accepted")
    print(
        json.dumps(
            {
                "fault": fault,
                "rejected": result.returncode != 0,
                "report_bytes": len(report_raw),
            }
        )
    )


def publish(objects, raw):
    pin = hashlib.sha256(raw).hexdigest()
    (objects / pin[:2]).mkdir(exist_ok=True)
    (objects / pin[:2] / pin).write_bytes(raw)
    return pin


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "fault",
        choices=[
            "depth",
            "ambiguous",
            "normal",
            "case",
            "source",
            "observation",
            "duplicate",
            "oversize",
            "complexity",
            "artifact",
            "mode",
            "missing_mode",
            "fresh_process",
        ],
    )
    args = parser.parse_args()
    probe(args.directory.resolve(), args.fault)
