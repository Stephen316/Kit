import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path
from time import monotonic
from zipfile import BadZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ApplicationWorkers.ApplicationProtocol import exclusive_rename, sync_directory, write_new
from Artifacts import ARTIFACT_BYTES, Artifacts
from Corpus import git
from Records import digest
from InferenceGrid.Authoring.DecodeCapture import DecodeCapture, SolidworksDecodeOptions
from InferenceGrid.Authoring.ReadNative import ReadBundle
from InferenceGrid.Authoring.ReadNativeEvidence import BindNativeEvidence
from InferenceGrid.Authoring.NativeReport import ParseNativeReport
from InferenceInputs import checksum, parse_metadata, read_file, sha256


METADATA_LIMIT = 16 * 1024 * 1024
CAPTURE_KINDS = {"capture.catalogue.solidworks", "capture.catalogue.solidworks.batch"}


def pinned_file(path, digest, limit=METADATA_LIMIT):
    content = read_file(path, limit)
    if sha256(content) != checksum(digest):
        raise ValueError(f"SHA-256 mismatch reading {path}")
    return content


def stored_file(store, pin, limit):
    digest = pin["sha256"]
    content = pinned_file(store.path(digest), digest, limit)
    if set(pin) != {"sha256", "size_bytes"} or len(content) != pin["size_bytes"]:
        raise ValueError(f"stored artifact size or descriptor differs for {digest}")
    return content


def completed_result(store, job):
    result_digest, receipt_digest = job["result"], job["receipt"]
    entry = parse_metadata(pinned_file(store.path(result_digest), result_digest))
    receipt = parse_metadata(pinned_file(store.path(receipt_digest), receipt_digest))
    process = entry["receipt"]
    records = entry["result"]["records"]
    execution = records["execution"]
    if (
        entry["session_version"] != 1
        or entry["result"]["outcome"] != "completed"
        or process["job_id"] != job["id"]
        or process["kind"] != job["kind"]
        or process["attempt"] != job["attempts"]
        or process["exit_status"] != 0
        or process["stop_reason"] is not None
        or process["orphan"] is not False
        or receipt["receipt_version"] != 1
        or receipt["outcome"] != "completed"
        or receipt["result_sha256"] != result_digest
        or receipt["job_id"] != job["id"]
        or receipt["attempt"] != job["attempts"]
        or receipt["generation"] != job["generation"]
        or receipt["fingerprint"] != job["fingerprint"]
        or execution["fingerprint"] != job["fingerprint"]
        or receipt["rule_version"] != execution["rule_version"]
        or receipt["tool_version"] != execution["tool_version"]
        or receipt["snapshot"]["definition_hash"] != execution["definition_sha256"]
        or {
            name: item["sha256"]
            for name, item in receipt["snapshot"]["inputs"].items()
        } != execution["input_sha256"]
    ):
        raise ValueError(f"stored result does not bind completed job {job['id']}")
    return entry, records


def choose_cases(report, selected):
    if report["schema_version"] != 1 or not isinstance(report["samples"], dict):
        raise ValueError("expected an authored catalogue result, version 1")
    requested = set(selected)
    if len(requested) != len(selected):
        raise ValueError("sample selection contains duplicates")
    cases = []
    for identity, sample in sorted(report["samples"].items()):
        if requested and identity not in requested:
            continue
        if not re.fullmatch(r"solidworks:[0-9a-f]{16}", identity) or sample["native_verified"] is not True:
            continue
        captures = [job for job in sample["jobs"] if job["kind"] in CAPTURE_KINDS]
        decodes = [job for job in sample["jobs"] if job["kind"] == "catalogue.decode"]
        if len(captures) != 1 or captures[0]["state"] != "completed" or len(decodes) != 1:
            raise ValueError(f"sample {identity} has an unexpected capture or decoder job roster")
        cases.append((identity, captures[0], decodes[0]))
    if requested - {case[0] for case in cases} or not cases:
        raise ValueError("sample selection requires retained, independently verified SOLIDWORKS captures")
    return cases


def previous_samples(store, job, capture_digest, bundle_digest, report_digest):
    if job["state"] != "completed":
        return None, {}
    _, records = completed_result(store, job)
    execution = records["execution"]
    inputs = execution["input_sha256"]
    expected = {"bundle": bundle_digest, "native.accepted": capture_digest}
    if "native.report" in inputs:
        expected["native.report"] = report_digest
    if inputs != expected:
        raise ValueError("previous decoder result belongs to a different capture")
    samples = {row["file"]: row for row in records["samples"]}
    if len(samples) != len(records["samples"]):
        raise ValueError("previous decoder result repeats an archive")
    return {"receipt_sha256": job["receipt"], "result_sha256": job["result"], **execution}, samples


def capture_inputs(case, store_directory, *, report_parser=ParseNativeReport):
    identity, capture_job, decode_job = case
    store = Artifacts(store_directory, create=False)
    accepted, records = completed_result(store, capture_job)
    original = records["cases"][identity] if "cases" in records else records
    role = original.get("bundle_artifact", "bundle")
    if (
        records["application"] != "solidworks"
        or original["native_verified"] is not True
        or identity != "solidworks:" + digest(original["case"])[:16]
    ):
        raise ValueError(f"stored native capture does not bind verified sample {identity}")
    pins = accepted["output_artifacts"]
    bundle = stored_file(store, pins[role], ARTIFACT_BYTES)
    sources = ReadBundle(bundle, original["archives"])
    report = report_parser(stored_file(store, pins["report"], METADATA_LIMIT))
    bindings = BindNativeEvidence(
        accepted, capture_job["result"], report, pins["report"], role, sources,
    )
    if any(not entry["independent"] for entry in bindings.values()):
        raise ValueError(f"sample {identity} lacks independent fresh-process observations")
    previous, old = previous_samples(
        store, decode_job, capture_job["result"], pins[role]["sha256"], pins["report"]["sha256"],
    )
    if previous is not None and (
        set(old) != set(sources) or any(row["source_sha256"] != bindings[name]["source_sha256"] for name, row in old.items())
    ):
        raise ValueError(f"previous decoder result has a different archive roster for {identity}")
    return records["execution"]["tool_version"], pins, role, sources, bindings, previous, old


def replay_case(case, store_directory, output, *, report_parser=ParseNativeReport):
    identity, capture_job, decode_job = case
    capture_revision, pins, role, sources, bindings, previous, old = capture_inputs(case, store_directory, report_parser=report_parser)
    folder_name = identity.split(":")[1]
    folder = output / folder_name
    folder.mkdir(mode=0o700)
    outcomes = []
    for index, (name, content) in enumerate(sorted(sources.items())):
        result, neutral = DecodeCapture(content, "solidworks", name, bindings[name])
        row = {"replay": result}
        if name in old:
            row["previous"] = {
                key: value for key, value in old[name].items()
                if key in {"status", "reason", "neutral_sha256", "unresolved", "native_source_evidence"}
            }
        if neutral is not None:
            filename = f"Document{index + 1:02}.json"
            evidence = json_bytes({
                "schema": 1,
                "kind": "catalogue-replay-document",
                "research_read_status": "unqualified",
                "portable_complete": False,
                "native_acceptance": "not_established",
                "neutral_sha256": result["neutral_sha256"],
                "document_json": neutral,
            })
            write_new(folder / filename, evidence)
            row["document"] = {"path": filename, "sha256": sha256(evidence)}
        outcomes.append(row)
    report_bytes = json_bytes({
        "sample": identity,
        "capture_receipt_sha256": capture_job["receipt"],
        "capture_result_sha256": capture_job["result"],
        "capture_revision": capture_revision,
        "native_report_sha256": pins["report"]["sha256"],
        "archive_bundle_sha256": pins[role]["sha256"],
        "previous_decoder": previous,
        "archives": outcomes,
    })
    write_new(folder / "Case.json", report_bytes)
    return {
        "sample": identity,
        "path": f"{folder_name}/Case.json",
        "sha256": sha256(report_bytes),
        "archives": len(outcomes),
        "status_counts": dict(Counter(row["replay"]["status"] for row in outcomes)),
    }


def json_bytes(record):
    encoded = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return encoded + b"\n"


def decoder_identity():
    files = (
        *(path for path in (ROOT / "src").rglob("*") if path.suffix in {".py", ".json", ".xz"}),
        *(ROOT / "re" / "automation").rglob("*.py"),
    )
    sources = {}
    for path in sorted(files):
        with path.open("rb") as source:
            sources[path.relative_to(ROOT).as_posix()] = hashlib.file_digest(source, "sha256").hexdigest()
    return {
        "revision": git(ROOT, "rev-parse", "HEAD").decode("ascii").strip(),
        "python": sys.version,
        "sources": sources,
        "options": SolidworksDecodeOptions(),
    }


def replay(report_path, expected_sha256, output, selected, workers):
    started = monotonic()
    report_path = Path(os.path.abspath(report_path))
    report = parse_metadata(pinned_file(report_path, expected_sha256))
    store = report_path.parent / "Store"
    if not (store / "objects").is_dir():
        raise ValueError("the catalogue result must be beside its retained Store directory")
    output = output.parent.resolve(strict=True) / output.name
    if os.path.lexists(output) or output.is_relative_to(report_path.parent.resolve()):
        raise ValueError("replay requires an unused output outside the original catalogue directory")
    cases = choose_cases(report, selected)
    state = decoder_identity()
    with tempfile.TemporaryDirectory(prefix=".catalogue-replay-", dir=output.parent) as container:
        staged = Path(container) / "Replay"
        staged.mkdir(mode=0o700)
        if workers == 1:
            outcomes = [replay_case(case, store, staged) for case in cases]
        else:
            with ProcessPoolExecutor(max_workers=min(workers, len(cases))) as pool:
                outcomes = list(pool.map(replay_case, cases, repeat(store), repeat(staged)))
        if decoder_identity() != state or sha256(read_file(report_path, METADATA_LIMIT)) != expected_sha256:
            raise ValueError("decoder or catalogue result changed during replay")
        counts = Counter()
        for outcome in outcomes:
            counts.update(outcome["status_counts"])
        result = {
            "schema": 1,
            "status": "completed" if set(counts) == {"read"} else "decode_unresolved",
            "source_catalogue_sha256": expected_sha256,
            "catalogue_plan_sha256": report["plan_sha256"],
            "decoder_revision": state["revision"],
            "decoder_identity_sha256": sha256(json_bytes(state)),
            "native_acceptance": "not_established",
            "portable_complete": False,
            "cases": outcomes,
            "archives": sum(counts.values()),
            "status_counts": dict(counts),
            "elapsed_seconds": round(monotonic() - started, 3),
        }
        write_new(staged / "Decoder.json", json_bytes(state))
        write_new(staged / "Replay.json", json_bytes(result))
        exclusive_rename(staged, output)
        sync_directory(output.parent)
    return {key: value for key, value in result.items() if key != "cases"} | {"result": str(output / "Replay.json")}


def main():
    parser = argparse.ArgumentParser(description="Replay retained SOLIDWORKS catalogue archives offline", allow_abbrev=False)
    parser.add_argument("--catalogue-result", type=Path, required=True)
    parser.add_argument("--catalogue-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sample", action="append", default=[], help="select a recorded SOLIDWORKS sample ID; repeat as needed")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    args = parser.parse_args()
    try:
        result = replay(args.catalogue_result, args.catalogue_sha256, args.output, args.sample, args.workers)
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, BadZipFile, subprocess.SubprocessError) as error:
        print(json.dumps({"error": str(error)[:2048], "error_type": type(error).__name__}), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 2 if result["status"] == "decode_unresolved" else 0


if __name__ == "__main__":
    sys.exit(main())
