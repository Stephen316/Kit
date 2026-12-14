import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation")]
from Records import digest, specification


def read_object(store, pin):
    raw = (store / "objects" / pin[:2] / pin).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError("object differs from recorded digest")
    return raw


def prepare_session(
    directory, accepted, capture_pin, receipt_pin, bundle_role, report_pin, store
):
    directory.mkdir()
    (directory / "inputs").mkdir()
    (directory / "work").mkdir()
    dependency = accepted["receipt"]["job_id"]
    bindings = {
        "native.accepted": {"dependency": dependency},
        "bundle": {"dependency": dependency, "artifact": bundle_role},
        "native.report": {"dependency": dependency, "artifact": "report"},
    }
    pins = {
        "native.accepted": capture_pin,
        "bundle": accepted["output_artifacts"][bundle_role]["sha256"],
        "native.report": report_pin,
    }
    job = specification(
        {
            "id": "offline-evidence:" + digest([capture_pin, bundle_role]),
            "kind": "catalogue.decode",
            "depends_on": [dependency],
            "inputs": bindings,
            "options": {"application": "solidworks"},
            "tool_version": "offline-artifact-replay@1",
            "rule_version": "native-evidence@1",
        }
    )
    dependencies = {dependency: {"receipt": receipt_pin, "result": capture_pin}}
    inputs = {
        role: {"binding": bindings[role], "sha256": pin, "path": "inputs/" + pin}
        for role, pin in pins.items()
    }
    for pin in set(pins.values()):
        (directory / "inputs" / pin).write_bytes(read_object(store, pin))
    snapshot = {
        "definition_hash": digest(job),
        "dependencies": dependencies,
        "inputs": {
            role: {"binding": row["binding"], "sha256": row["sha256"]}
            for role, row in inputs.items()
        },
    }
    packet = {
        "session_version": 1,
        "job": job,
        "dependencies": dependencies,
        "inputs": inputs,
        "fingerprint": digest(snapshot),
        "work": "work",
        "result": "result.json",
    }
    (directory / "job.json").write_text(json.dumps(packet), encoding="utf-8")


def replay(store, report_pins, output, limit):
    output.mkdir(parents=True)
    with sqlite3.connect(f'file:{store / "ledger.sqlite3"}?mode=ro', uri=True) as db:
        captures = db.execute(
            "select result,receipt from jobs where kind='capture.catalogue.solidworks.batch' and state='completed'"
        ).fetchall()
    source_pin = source_digest()
    rows = []
    seen_reports = set()
    for capture_pin, receipt_pin in captures:
        accepted = json.loads(read_object(store, capture_pin))
        report_pin = accepted["output_artifacts"].get("report", {}).get("sha256")
        if report_pin not in report_pins:
            continue
        seen_reports.add(report_pin)
        for bundle_role in sorted(accepted["result"]["records"]["bundles"]):
            if limit is not None and len(rows) >= limit:
                break
            session = output / f"Session{len(rows):04d}"
            prepare_session(
                session,
                accepted,
                capture_pin,
                receipt_pin,
                bundle_role,
                report_pin,
                store,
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
                timeout=600,
            )
            if result.returncode:
                raise RuntimeError(result.stdout + result.stderr)
            decoded = json.loads((session / "result.json").read_bytes())
            for sample in decoded["records"]["samples"]:
                if (
                    sample.get("portable_complete") is not False
                    or sample.get("native_acceptance") != "not_established"
                ):
                    raise ValueError("replay changed portable qualification")
                evidence = sample.get("native_source_evidence")
                if evidence is None or evidence["report_sha256"] != report_pin:
                    raise ValueError("replay lost the bound native source evidence")
            rows.append(
                {
                    "capture_result_sha256": capture_pin,
                    "report_sha256": report_pin,
                    "bundle_artifact": bundle_role,
                    "result_sha256": hashlib.sha256(
                        (session / "result.json").read_bytes()
                    ).hexdigest(),
                    "samples": len(decoded["records"]["samples"]),
                    "comparisons": sum(
                        len(sample["native_source_evidence"]["comparisons"])
                        for sample in decoded["records"]["samples"]
                    ),
                    "nonmatches": sum(
                        sum(
                            row["status"] != "matched"
                            for row in sample["native_source_evidence"]["comparisons"]
                        )
                        for sample in decoded["records"]["samples"]
                    ),
                }
            )
    if set(report_pins) != seen_reports:
        raise ValueError("one or more requested reports have no accepted capture")
    if not rows:
        raise ValueError("no accepted captures matched the requested reports")
    if source_digest() != source_pin:
        raise ValueError("reader sources changed during replay")
    summary = {
        "reader_source_sha256": source_pin,
        "replay_tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "sdk_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "replays": rows,
        "portable_complete": False,
        "native_acceptance": "not_established",
    }
    (output / "Summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "bundles": len(rows),
                "samples": sum(row["samples"] for row in rows),
                "nonmatches": sum(row["nonmatches"] for row in rows),
            }
        )
    )


def source_digest():
    paths = sorted([*ROOT.glob("src/**/*.py"), *ROOT.glob("re/automation/**/*.py")])
    return digest(
        [
            (
                path.relative_to(ROOT).as_posix(),
                hashlib.sha256(path.read_bytes()).hexdigest(),
            )
            for path in paths
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--report", action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    replay(args.store.resolve(), args.report, args.output.resolve(), args.limit)
