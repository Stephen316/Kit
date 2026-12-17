# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from zipfile import BadZipFile

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "re/automation"))

from InferenceGrid.Authoring.DecodeCapture import DecodeCapture
from InferenceGrid.Authoring.ReadNative import ReadBundle
from NativeAcceptance.Records import ReadBytes
from Records import digest
from ReaderEvidence import reader_evidence


def Object(store, key, limit=16 * 1024 * 1024):
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("invalid controller object identity")
    path = store / "objects" / key[:2] / key
    if path.resolve(strict=True) != path:
        raise ValueError("redirected controller object")
    data = ReadBytes(path, limit)
    if sha256(data).hexdigest() != key:
        raise ValueError("controller hash mismatch")
    return data


def Result(store, job, kind):
    ledger = store / "ledger.sqlite3"
    if ledger.resolve(strict=True) != ledger:
        raise ValueError("redirected ledger")
    with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        row = db.execute("SELECT * FROM jobs WHERE id=? AND state='completed' AND kind=?",
                         (job["id"], kind)).fetchone()
    if not row or any(row[k] != job[k] for k in ("receipt","result","fingerprint","generation")):
        raise ValueError("controller job and report differ")
    receipt = json.loads(Object(store, row["receipt"]))
    result = json.loads(Object(store, row["result"]))
    if (receipt["job_id"] != job["id"] or receipt["generation"] != row["generation"]
            or receipt["outcome"] != "completed" or receipt["result_sha256"] != row["result"]
            or receipt["fingerprint"] != row["fingerprint"] or result["receipt"]["job_id"] != job["id"]
            or result["result"]["outcome"] != "completed"
            or result["result"]["records"]["execution"]["fingerprint"] != row["fingerprint"]):
        raise ValueError("controller receipt mismatch")
    return result


def Replay(run, identity, sample, history):
    store = run / "Store"
    capture, decode = history["jobs"]
    result = Result(store, capture, "capture.catalogue.solidworks.batch")
    records = result["result"]["records"]
    proof = records["cases"][identity]
    if (records["application"] != "solidworks" or proof["native_verified"] is not True
            or proof["verification_mode"] != "fresh_process"
            or identity != "solidworks:" + digest(proof["case"])[:16]
            or sample["case"] != dict(proof["case"], id=identity.split(":")[1])):
        raise ValueError("native case mismatch")
    role = proof["bundle_artifact"]
    descriptor = result["output_artifacts"][role]
    data = Object(store, descriptor["sha256"], 256 * 1024 * 1024)
    if len(data) != descriptor["size_bytes"] or proof["archives"] != records["bundles"][role]:
        raise ValueError("native archive roster mismatch")
    sources = ReadBundle(data, proof["archives"])
    original = Result(store, decode, "catalogue.decode")["result"]["records"]["samples"]
    prior = {item["file"]: item for item in original}
    if set(prior) != set(sources) or len(prior) != len(original):
        raise ValueError("original decoder inputs differ")
    files = []
    for name, source in sorted(sources.items()):
        before = prior[name]
        if before["source_sha256"] != sha256(source).hexdigest():
            raise ValueError("original decoder bytes differ")
        report, neutral = DecodeCapture(source, "solidworks", name)
        report["previous"] = {k: before.get(k) for k in ("neutral_sha256","status","counts")}
        if neutral is not None:
            document = json.loads(neutral)
            report["diagnostics"] = document.get("diagnostics", [])
            report["scalar_gaps"] = [issue for issue in reader_evidence(document)["unresolved"]
                                     if issue["reason"] in ("unresolved_inch_dimension", "uninterpreted_native_code")]
        files.append(report)
    return dict(feature=sample["feature"], run=run.name, sample=identity, files=files,
                capture_result=capture["result"], original_result=decode["result"],
                bundle=descriptor["sha256"])


def SourceKey(row):
    return row[1], *(job["result"] for job in row[3]["jobs"])


def ReportKey(case):
    return case["sample"], case["capture_result"], case["original_result"]


def Candidates(state, requested):
    groups = defaultdict(list)
    counts = defaultdict(Counter)
    seen, pinned = set(), {}
    for entry in reversed(state["cohorts"]):
        run = Path(entry["run"])
        raw = ReadBytes(run / "AuthoringPlan.json")
        if sha256(raw).hexdigest() != entry["hashes"]["AuthoringPlan.json"]:
            raise ValueError("plan changed")
        plan = json.loads(raw)
        path = run / "CatalogueResult.json"
        if not path.exists():
            continue
        data = ReadBytes(path, 16 * 1024 * 1024)
        pinned[run.name] = sha256(data).hexdigest()
        result = json.loads(data)
        if result["plan_sha256"] != plan["inputs_sha256"]:
            raise ValueError("result and plan differ")
        for identity, history in sorted(result["samples"].items()):
            sample = plan["samples"][identity]
            feature = sample["feature"]
            if sample["application"] != "solidworks":
                continue
            counts[feature][history["status"]] += 1
            if (history["status"] in ("read","decode_unresolved") and history["native_verified"] is True
                    and identity not in seen):
                row = (run,identity,sample,history)
                if requested is not None and SourceKey(row) not in requested:
                    continue
                groups[feature].append(row)
                seen.add(identity)
    if requested is not None and {SourceKey(row) for rows in groups.values() for row in rows} != requested:
        raise ValueError("the complete requested receipt roster is unavailable")
    return groups, counts, pinned


def Pin(root):
    git = ["git","-C",str(root)]
    if subprocess.check_output(git + ["status","--porcelain","--untracked-files=all","--","src"]):
        raise ValueError("select a clean SDK checkout")
    return subprocess.check_output(git + ["rev-parse","HEAD"],text=True).strip()


def Main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("snapshot",type=Path)
    parser.add_argument("--reader-root",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--previous", type=Path, action="append", default=[])
    parser.add_argument("--match", type=Path)
    parser.add_argument("--per-feature",type=int)
    args = parser.parse_args()
    if args.match and (args.previous or args.per_feature is not None):
        parser.error("exact replay cannot skip or limit the requested roster")
    if args.per_feature is None:
        args.per_feature = 1
    if args.per_feature < 1 or args.output.exists() or args.output.is_symlink():
        parser.error("use a positive case limit and an unused output path")
    root = args.reader_root.resolve(strict=True)
    revision = Pin(root)
    sys.path.insert(0,str(root / "src"))
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(root / "src"):
        raise ValueError("wrong SDK checkout")
    raw = ReadBytes(args.snapshot)
    requested = None
    match_pin = None
    if args.match:
        original = ReadBytes(args.match)
        prior = json.loads(original)
        if prior["errors"] or not prior["cases"]:
            raise ValueError("exact replay requires a nonempty report without evidence errors")
        requested = {ReportKey(case) for case in prior["cases"]}
        if len(requested) != len(prior["cases"]):
            raise ValueError("duplicate receipt in requested roster")
        match_pin = sha256(original).hexdigest()
        args.per_feature = len(requested)
    groups, counts, pins = Candidates(json.loads(raw), requested)
    done = set()
    for previous in args.previous:
        prior = json.loads(ReadBytes(previous))
        if prior["reader_revision"] == revision:
            done.update(ReportKey(case) for case in prior["cases"])
    results, errors, actions = [], [], {}
    for feature in sorted(counts):
        candidates = groups[feature]
        if requested is not None and not candidates:
            continue
        pending = [row for row in candidates if SourceKey(row) not in done]
        start, failures = len(results), len(errors)
        for candidate in pending[:args.per_feature]:
            try:
                results.append(Replay(*candidate))
            except (OSError,ValueError,TypeError,RuntimeError,KeyError,sqlite3.Error,BadZipFile) as error:
                errors.append(dict(feature=feature,sample=candidate[1],reason=str(error)))
        files = [f for case in results[start:] for f in case["files"]]
        gaps = Counter(issue["reason"] for f in files for issue in f.get("unresolved",[]))
        if len(errors) != failures:
            action = "inspect_rejected_evidence"
        elif not candidates:
            action = "inspect_capture_status"
        elif not pending:
            action = "wait_for_changed_reader_or_evidence"
        elif any(f["status"] == "unsupported" for f in files):
            action = "implement_reader_support"
        elif gaps:
            action = "resolve_decoder_findings"
        else:
            action = "require_independent_qualification"
        actions[feature] = dict(action=action, distinct_cases=len(candidates),
                                already_replayed=len(candidates)-len(pending),
                                remaining_cases=max(0,len(pending)-args.per_feature),
                                unresolved=gaps)
    if Pin(root) != revision:
        raise ValueError("SDK changed during replay")
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(dict(snapshot_sha256=sha256(raw).hexdigest(),reader_revision=revision,
                       result_pins=pins,matched_report_sha256=match_pin,history=counts,actions=actions,cases=results,errors=errors,native_acceptance="not_established"),
                  stream,indent=2,allow_nan=False)
    if errors:
        return 1
    return 3 if any(f["status"]!="read" for c in results for f in c["files"]) else 0


if __name__ == "__main__":
    sys.exit(Main())
