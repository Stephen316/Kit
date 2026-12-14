import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "re" / "automation"))

from Artifacts import Artifacts
from Records import digest


def capture(directory, mode, name, store, height=False):
    source = ROOT / "re/automation/PairedCaptures/P03/solidworks-db1390476325"
    evidence = json.loads((source / "receipt.json").read_bytes())
    original = next(row for row in evidence["native_files"] if row["file"] == name)
    member = {key: original[key] for key in ("sha256", "size_bytes")}
    depth = 12 if name == "P03-solidworks-edit-depth_mm-12.SLDPRT" else 10
    case = {"recipe": "P03", "parameters": {"depth_mm": depth}}
    if height:
        case["parameters"] = {"height_mm": 23 if "-edit-height_mm-23." in name else 20}
    identity = "solidworks:" + digest(case)[:16]
    application = "solidworks"
    payload = io.BytesIO()
    with ZipFile(payload, "w") as archive:
        archive.writestr(name, (source / name).read_bytes())
    bundle_raw = payload.getvalue()
    bundle = directory / (name + ".zip")
    bundle.write_bytes(bundle_raw)
    bundle_pin = store.put_file(bundle)
    measurements = json.loads((source / "measurements.json").read_bytes())
    reopened = measurements["observations"]["reopened_files"][name]
    report = {
        "application": application,
        "case": case,
        "verification_mode": "fresh_process" if mode == "missing_mode" else mode,
        "archives": [original],
        "measurements": {"observations": {"reopened_files": {name: reopened}}},
    }
    report_path = directory / (name + ".json")
    report_path.write_text(json.dumps(report), encoding="utf-8")
    report_pin = store.put_file(report_path)
    capture = {
        "id": "capture:" + identity,
        "kind": "capture.catalogue.solidworks",
        "state": "completed",
        "attempts": 1,
        "generation": 1,
        "fingerprint": digest({"case": case}),
    }
    execution = {
        "fingerprint": capture["fingerprint"], "tool_version": "fixture",
        "rule_version": "fixture", "definition_sha256": digest(case), "input_sha256": {},
    }
    record = {
        "session_version": 1,
        "receipt": {
            "job_id": capture["id"], "kind": capture["kind"], "attempt": 1,
            "exit_status": 0, "orphan": False, "stop_reason": None,
        },
        "result": {"outcome": "completed", "records": {
            "application": application, "case": case, "native_verified": True,
            "archives": {name: member}, "verification_mode": mode,
            "execution": execution,
        }},
        "output_artifacts": {
            "report": {"sha256": report_pin, "size_bytes": report_path.stat().st_size},
            "bundle": {"sha256": bundle_pin, "size_bytes": len(bundle_raw)},
        },
    }
    if mode == "missing_mode":
        record["result"]["records"].pop("verification_mode")
    capture["result"] = store.put_record(record)
    capture["receipt"] = store.put_record({
        "receipt_version": 1, "outcome": "completed", "result_sha256": capture["result"],
        "job_id": capture["id"], "attempt": 1, "generation": capture["generation"],
        "fingerprint": capture["fingerprint"],
        "tool_version": execution["tool_version"], "rule_version": execution["rule_version"],
        "snapshot": {"definition_hash": execution["definition_sha256"], "inputs": {}},
    })
    decode = {"id": "decode:" + identity, "kind": "catalogue.decode", "state": "queued"}
    sample = {"native_verified": True, "status": "decode_unresolved", "jobs": [capture, decode]}
    setup = {"sample": identity, "bundle": str(store.path(bundle_pin)),
             "receipt": str(store.path(capture["receipt"])), "member": member}
    return identity, sample, setup, case


def fixture(directory, mode, grouped=False, height=False):
    store = Artifacts(directory / "Store")
    base = "P03-solidworks-baseline-a.SLDPRT"
    names = [base, "P03-solidworks-edit-depth_mm-12.SLDPRT"] if grouped else [base]
    if height:
        names = ["P03-solidworks-baseline-b.SLDPRT", "P03-solidworks-edit-height_mm-23.SLDPRT"]
    samples = [capture(directory, mode, name, store, height) for name in names]
    result = {
        "schema_version": 1, "plan_sha256": digest(names), "status": "coverage_incomplete",
        "samples": {identity: sample for identity, sample, _, _ in samples},
    }
    (directory / "CatalogueResult.json").write_text(json.dumps(result), encoding="utf-8")
    plan = {"inputs_sha256": result["plan_sha256"], "mode": "discovery", "samples": {
        identity: {"feature": "family:extrude:boss-base-extrude", "case": case}
        for identity, _, _, case in samples
    }}
    (directory / "AuthoringPlan.json").write_text(json.dumps(plan), encoding="utf-8")
    print(json.dumps([setup for _, _, setup, _ in samples] if grouped else samples[0][2]))


if __name__ == "__main__":
    fixture(Path(sys.argv[1]), sys.argv[2], grouped="--grouped" in sys.argv[3:], height="--height" in sys.argv[3:])
