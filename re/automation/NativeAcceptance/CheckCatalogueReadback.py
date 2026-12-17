# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "re/automation"))

from NativeAcceptance.CatalogueReadback.FeatureProgress import InventoryProgress
from NativeAcceptance.CatalogueReadback.AcceptedCapture import AcceptedCapture
from NativeAcceptance.CatalogueReadback.CompareBossFrame import BindBossFrame
from NativeAcceptance.CatalogueReadback.CompareReadback import CompareReadback
from NativeAcceptance.CatalogueReadback.ReadCheckpoint import ReadCheckpoint
from NativeAcceptance.CatalogueReadback.TimelineInventory import SummarizeTimelines, TimelineInventory
from NativeAcceptance.Records import ReadJson
from Records import digest
from ReaderEvidence import reader_evidence


def VerifyArchive(name, data, native, recipe):
    from convert import open_document

    def decode():
        return open_document(data, source_format="solidworks.sldprt", strict=True,
                             include_brep=True, include_tessellation=False)

    document = decode()
    neutral = document.to_json(indent=None)
    if decode().to_json(indent=None) != neutral:
        raise ValueError("non-deterministic public decode: " + name)
    checks = CompareReadback(document, native, recipe)
    neutral_document = json.loads(neutral)
    findings = reader_evidence(neutral_document)["unresolved"]
    unresolved = [{"path": item["path"], "reason": item["reason"]} for item in findings]
    measured = BindBossFrame(neutral_document, checks, unresolved) if recipe == "P03" else []
    result = dict(file=name, source_sha256=sha256(data).hexdigest(),
                neutral_sha256=sha256(neutral.encode()).hexdigest(),
                checks=checks, matched=all(c["status"] == "passed" for c in checks),
                measured_feature_fields=measured, unresolved=unresolved)
    result["timeline_inventory"] = TimelineInventory(document, native, data)
    return result


def SourceRevision(root, scope="src"):
    git = ["git", "-C", str(root)]
    revision = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=all", "--", scope]):
        raise ValueError("use an unchanged committed checkout for " + scope)
    return revision


def Main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("run", type=Path)
    parser.add_argument("--checkpoint", required=True, action="append")
    parser.add_argument("--reader-root", type=Path, default=ROOT)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--require-inventory", action="store_true",
                        help="also require an unambiguous full timeline in native order")
    args = parser.parse_args()
    root = args.reader_root.resolve(strict=True)
    run = args.run.resolve(strict=True)
    if args.output.exists() or args.output.is_symlink():
        parser.error("use an unused report path")
    if len(set(args.checkpoint)) != len(args.checkpoint):
        parser.error("repeated checkpoint")
    verifier = SourceRevision(ROOT, "re/automation")
    source = root / "src"
    sys.path.insert(0, str(source))
    revision = SourceRevision(root)
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(source):
        raise ValueError("decoder imported outside the selected source checkout")
    stock = subprocess.check_output(["git", "-C", str(ROOT), "show",
                                     "HEAD:re/solidworks/examples/.SLDPRT/example.SLDPRT"])
    stock_pin = sha256(stock).hexdigest()
    plan = ReadJson(run / "AuthoringPlan.json")
    cases = []
    identities = set()
    for key in args.checkpoint:
        measured, archives, case = ReadCheckpoint(run, key, stock_pin)
        if case in identities:
            raise ValueError("two checkpoints cannot count as separate cases for the same input")
        identities.add(case)
        sample = plan["samples"]["solidworks:" + case[:16]]
        if sample["case"] != dict(measured["configured_case"], id=case[:16]):
            raise ValueError("planned sample differs from measured case")
        capture = AcceptedCapture(run, plan, measured["configured_case"], archives)
        observed = measured["observations"]["reopened_files"]
        results = [VerifyArchive(name, data, observed[name], measured["recipe_id"])
                   for name, data in sorted(archives.items())]
        cases.append(dict(checkpoint=key, capture=capture, case=case, feature=sample["feature"],
                          measurements_sha256=digest(measured),
                          build=measured["exact_application_build"],
                          author_pid=measured["authoring_process_id"], reopen_pid=measured["reopen_process_id"],
                          files=results))
    if SourceRevision(root) != revision:
        raise ValueError("decoder changed during readback")
    matched = all(item["matched"] for case in cases for item in case["files"])
    if SourceRevision(ROOT, "re/automation") != verifier:
        raise ValueError("verifier changed during readback")
    report = dict(schema_version=1, reader_revision=revision, stock_control_sha256=stock_pin,
                  verifier_revision=verifier, author_plan_sha256=digest(plan),
                  control="fresh open before each process group, retained read-only recheck after",
                  compared_files=sum(len(case["files"]) for case in cases),
                  author_revision=plan["source_revision"], cases=cases, measured_fields_match=matched,
                  scope="P01/P02/P03 reopened geometry, driving values or catalogue extrusion operation",
                  portable_complete=False, native_acceptance="not_established")
    timeline = SummarizeTimelines(cases)
    if timeline is not None:
        report["timeline_inventory_summary"] = timeline
    report["feature_progress"] = InventoryProgress(cases)
    report["inventory_required"] = args.require_inventory
    verified = all(row["measured_inventory_verified"] for row in report["feature_progress"].values())
    serialized = json.dumps(report, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write(serialized + "\n")
    return 0 if matched and (not args.require_inventory or verified) else 3


if __name__ == "__main__":
    try:
        sys.exit(Main())
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit("native readback refused: " + str(error))
