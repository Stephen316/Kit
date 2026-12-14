import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import sqlite3
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "re/automation")]

from convert import open_document
from convert import __file__ as convert_file
from ReaderEvidence import reader_evidence


def read_object(store, digest):
    raw = (store / "objects" / digest[:2] / digest).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("research object hash differs")
    return raw


def replay(store, report_hash, expect_native):
    with sqlite3.connect(f"file:{store / 'ledger.sqlite3'}?mode=ro", uri=True) as db:
        results = db.execute(
            "select result from jobs where kind = ? and state = ?",
            ("capture.catalogue.solidworks.batch", "completed"),
        ).fetchall()
    captures = []
    for (digest,) in results:
        result = json.loads(read_object(store, digest))
        if result["output_artifacts"].get("report", {}).get("sha256") == report_hash:
            captures.append((digest, result))
    if len(captures) != 1:
        raise ValueError("report must belong to exactly one completed capture")
    capture_hash, capture = captures[0]
    report_bytes = read_object(store, report_hash)
    if len(report_bytes) != capture["output_artifacts"]["report"]["size_bytes"]:
        raise ValueError("report size differs from accepted artifact")
    report = json.loads(report_bytes)
    rows = []
    for case in report["cases"]:
        measured = case["measurements"]["observations"]["reopened_files"]
        archives = {entry["file"]: entry for entry in case["archives"]}
        candidates = []
        for accepted in capture["result"]["records"]["cases"].values():
            if accepted["case"] == case["case"]:
                candidates.append(accepted)
        if len(candidates) != 1:
            raise ValueError("case must have one accepted bundle identity")
        accepted = candidates[0]
        if accepted["native_verified"] is not True:
            raise ValueError("source capture lacks independent fresh native verification")
        bundle_role = accepted["bundle_artifact"]
        bundle_hash = capture["output_artifacts"][bundle_role]["sha256"]
        bundle_bytes = read_object(store, bundle_hash)
        with zipfile.ZipFile(io.BytesIO(bundle_bytes)) as bundle:
            for name, observed in sorted(measured.items()):
                features = [
                    feature for feature in observed["feature_tree"]
                    if feature["name"] == "RecipeFeature"
                    and (feature.get("operation") or {}).get("kind") == "extrude"
                    and feature["operation"].get("end1") == 6
                ]
                if not features:
                    continue
                if len(features) != 1:
                    raise ValueError("native midplane operation is ambiguous")
                raw = bundle.read(name)
                digest = hashlib.sha256(raw).hexdigest()
                if digest != archives[name]["sha256"] or len(raw) != archives[name]["size_bytes"]:
                    raise ValueError("native source differs from measured archive")
                document = open_document(raw, source_format="solidworks.sldprt", strict=True,
                                         include_brep=False, include_tessellation=False)
                neutral = document.to_json(indent=None)
                repeated = open_document(raw, source_format="solidworks.sldprt", strict=True,
                                         include_brep=False, include_tessellation=False).to_json(indent=None)
                if neutral != repeated:
                    raise ValueError("public reader is not deterministic")
                steps = [step for step in document.feature_timeline if step.name == "RecipeFeature"]
                if len(steps) != 1 or steps[0].definition is None:
                    raise ValueError("reader did not retain the measured operation")
                step = steps[0]
                definition = step.definition
                expected = "native:6" if expect_native else "mid_plane"
                if definition.end_condition != expected or definition.symmetric != (not expect_native):
                    raise ValueError("public midplane semantics differ from the expected reader revision")
                expected_attribute = "native:6" if expect_native else "mid_plane"
                if step.attributes["end_condition"] != expected_attribute:
                    raise ValueError("operation attributes disagree with typed termination")
                depth_mm = features[0]["operation"]["depth1_m"] * 1000
                if definition.length is None or not math.isclose(definition.length.value, depth_mm, rel_tol=1e-10, abs_tol=1e-10):
                    raise ValueError("reader midplane depth differs from independent native measurement")
                evidence = reader_evidence(json.loads(neutral))
                if evidence["portable_complete"] or evidence["native_acceptance"] != "not_established":
                    raise ValueError("bounded semantic repair changed qualification")
                rows.append({"file": name, "source_sha256": digest, "bundle_sha256": bundle_hash,
                             "native_end1": 6, "native_depth_mm": depth_mm,
                             "reader_end_condition": definition.end_condition,
                             "reader_symmetric": definition.symmetric,
                             "reader_depth_mm": definition.length.value,
                             "neutral_sha256": hashlib.sha256(neutral.encode()).hexdigest(),
                             "remaining_unresolved": evidence["counts"]["unresolved"]})
    if not rows:
        raise ValueError("report has no independently measured midplane archives")
    return {"capture_result_sha256": capture_hash, "report_sha256": report_hash,
            "samples": rows, "portable_complete": False, "native_acceptance": "not_established"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--report", action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expect-native", action="store_true")
    args = parser.parse_args()
    sdk_root = Path(convert_file).resolve().parents[2]
    source_files = [(str(path.relative_to(sdk_root)).replace("\\", "/"), hashlib.sha256(path.read_bytes()).hexdigest())
                    for path in sorted((sdk_root / "src").rglob("*.py"))]
    result = {"sdk_revision": subprocess.check_output(["git", "-C", str(sdk_root), "rev-parse", "HEAD"], text=True).strip(),
              "sdk_source_sha256": hashlib.sha256(json.dumps(source_files, separators=(",", ":")).encode()).hexdigest(),
              "reports": [replay(args.store.resolve(), digest, args.expect_native) for digest in args.report]}
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(json.dumps({"reports": len(result["reports"]), "samples": sum(len(row["samples"]) for row in result["reports"])}))
