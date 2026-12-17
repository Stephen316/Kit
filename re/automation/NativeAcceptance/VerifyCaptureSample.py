# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from NativeAcceptance.Records import FileHash, ReadBytes, WriteJson
from NativeAcceptance.RunCase import RunCase
from CaptureTools.Catalogue.SolidWorks.VerifyRoutine import VerifyRoutine


def pinned(path, digest, limit):
    data = ReadBytes(path, limit)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"capture digest differs for {path.name}")
    return data


def candidate(path, digest, routine_digest):
    receipt = json.loads(pinned(path, digest, 1 << 20))
    if receipt["measurements"] != "measurements.json" or receipt["errors"]:
        raise ValueError("invalid native capture receipt")
    measure = json.loads(pinned(path.with_name("measurements.json"), receipt["measurement_receipt_sha256"], 16 << 20))
    recipe = receipt["recipe_id"]
    if (measure["recipe_id"] != recipe or measure["configuration_sha256"] != receipt["configuration_sha256"]
            or measure["verification_mode"] != "document_reopen" or measure["errors"]):
        raise ValueError("routine capture identity or measurement differs")
    output = path.parent.parent
    routine = json.loads(pinned(output / "Routine.json", routine_digest, 1 << 20))
    manifest = json.loads(pinned(output.parent / "BatchManifest.json", routine["manifest_sha256"], 1 << 20))
    config = output / "ConfiguredCase.json"
    configured = json.loads(pinned(config, routine["configuration_sha256"], 1 << 20))
    if not any(Path(item["output"]).absolute() == output.absolute() and Path(item["configuration"]).absolute() == config.absolute() for item in manifest["cases"]):
        raise ValueError("routine batch did not include this configured output")
    first = json.loads(ReadBytes(path.with_name("first.json"), 16 << 20))
    if (path.parent.name != recipe or configured != first["configured_case"] or configured != measure["configured_case"]
            or routine["configuration_sha256"] != receipt["configuration_sha256"] or first["configuration_sha256"] != routine["configuration_sha256"]
            or routine["pid"] != first["authoring_process_id"]):
        raise ValueError("routine process or configured case differs from capture")
    row = first["first_save"]
    source = path.with_name(row["file"])
    if source.suffix.lower() != ".sldprt" or row["sha256"] != routine["baseline_sha256"] or row not in receipt["native_files"]:
        raise ValueError("first save differs from routine baseline")
    if row not in measure["saves"] or row["save_errors"] or row["save_warnings"]:
        raise ValueError("baseline save lacks clean matching evidence")
    if source.stat().st_size != row["size_bytes"] or not 0 < row["size_bytes"] <= 64 << 20:
        raise ValueError("capture size exceeds budget or differs from receipt")
    VerifyRoutine(output, measure, receipt["configuration_sha256"])
    base = measure["observations"]["baseline"]
    count = sum(bool(node.get("operation")) for node in base["feature_tree"])
    return {"receipt": str(path.absolute()), "receipt_sha256": digest, "source": str(source.absolute()),
            "measurement_sha256": receipt["measurement_receipt_sha256"], "recipe": recipe,
            "routine_sha256": routine_digest, "capture_process": routine,
            "configuration_sha256": receipt["configuration_sha256"], "archive": row, "operation_count": count,
            "configuration": base["configuration"], "volume_mm3": base["volume_mm3"], "body_count": base["body_count"]}


def volume(snapshot, plan):
    bodies = snapshot["bodies"]
    if (snapshot["configuration"] != plan["configuration"] or len(bodies) != plan["body_count"] or not bodies
            or any(feature["health"] for feature in snapshot["features"])
            or any(not math.isfinite(body["volume_mm3"]) or body["volume_mm3"] <= 0 for body in bodies)):
        raise ValueError("native configuration, body count, volume or feature health differs")
    return sum(body["volume_mm3"] for body in bodies)


def main():
    parser = argparse.ArgumentParser(description="Select one retained baseline and verify one linear edit in a fresh SOLIDWORKS process")
    parser.add_argument("mode", choices=("plan", "verify"))
    parser.add_argument("--receipt", nargs=3, action="append", required=True, metavar=("PATH", "SHA256", "ROUTINE_SHA256"))
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= len(args.receipt) <= 16 or not 0 <= args.seed < 2**64:
        parser.error("supply one to sixteen pinned receipts and an unsigned 64-bit seed")
    work = args.output.absolute()
    work.mkdir(exist_ok=False)
    try:
        rows = [candidate(Path(path), digest, routine_digest) for path, digest, routine_digest in args.receipt]
        plan = max(rows, key=lambda row: (row["operation_count"], row["receipt_sha256"]))
        archive = plan["archive"]
        source = Path(plan["source"])
        data = pinned(source, archive["sha256"], 64 << 20)
        if len(data) != archive["size_bytes"]:
            raise ValueError("captured baseline size differs")
        WriteJson(work / "plan.json", {"seed": args.seed, "candidates": rows, "selected": plan})
        if args.mode == "plan":
            return 0
        copy = work / source.name
        with copy.open("xb") as stream:
            stream.write(data)
        result = RunCase("solidworks", work, copy, "capture_sample", {}, plan["configuration"], sample_seed=args.seed)
        if result["status"] != "measured" or result["source_sha256"] != archive["sha256"] or FileHash(source) != archive["sha256"]:
            raise ValueError(result.get("error", "capture or native result changed"))
        capture = plan["capture_process"]
        if (result["pid"], result["process_start"]) == (capture["pid"], f"windows:{capture['created']}"):
            raise ValueError("verification reused the capture process")
        edit, = result["edits"]
        for snapshot in (result["opened"], result["rebuilt"], edit["restored"]):
            if not math.isclose(volume(snapshot, plan), plan["volume_mm3"], rel_tol=1e-7, abs_tol=1e-8):
                raise ValueError("measured baseline or restored volume differs from capture")
        if math.isclose(volume(edit["measured"], plan), plan["volume_mm3"], rel_tol=1e-7, abs_tol=1e-8):
            raise ValueError("driving edit produced no measurable volume change")
        WriteJson(work / "result.json", {"status": "verified_sample_edit", "receipt_sha256": plan["receipt_sha256"],
                  "source_sha256": archive["sha256"], "response_sha256": FileHash(work / "response.json"),
                  "edited_sha256": FileHash(work / edit["saved"]), "selection": result["selection"]})
        return 0
    except Exception as error:
        WriteJson(work / "result.json", {"status": "failed", "error": str(error)[:2048]})
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
