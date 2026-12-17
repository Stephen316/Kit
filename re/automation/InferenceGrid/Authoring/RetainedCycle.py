# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4

from ReplayRetained import Candidates, Pin, ReadBytes, Replay, ROOT, SourceKey
from Records import digest


def Publish(path, data):
    temporary = path.with_suffix(".partial")
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    for attempt in range(10):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(0.05 * (attempt + 1))


def Clean(root, revision):
    if Pin(root) != revision or subprocess.check_output(
        ["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all", "--", "re/automation"]
    ):
        raise ValueError(f"untrusted or changed revision at {root}")


def Checkpoints(run):
    result = defaultdict(list)
    for path in sorted(run.glob("NativeCheckpoints/*/*.json")):
        record = json.loads(ReadBytes(path))
        if record["exhausted"] is None and len(record["outcomes"]) == 1:
            case, outcome = next(iter(record["outcomes"].items()))
            if outcome is None:
                result[case].append(path.stem)
    return result


def Measure(verifier, reader, pins, row, checkpoint, target):
    run, identity, sample, history = row
    command = [sys.executable, "-B", verifier / "re/automation/NativeAcceptance/CheckCatalogueReadback.py",
               run, "--reader-root", reader, "--require-inventory", "--checkpoint", checkpoint, "--output", target]
    result = subprocess.run(command, capture_output=True, timeout=600)
    if result.returncode not in (0, 3):
        raise ValueError(result.stderr.decode(errors="replace")[-500:] or "readback refused")
    report = json.loads(ReadBytes(target))
    case, = report["cases"]
    if (report["reader_revision"] != pins["reader"] or report["verifier_revision"] != pins["verifier"]
            or report["inventory_required"] is not True or case["checkpoint"] != checkpoint
            or case["case"] != CaseKey(sample) or case["capture"]["result_sha256"] != history["jobs"][0]["result"]
            or case["feature"] != sample["feature"] or not case["files"]):
        raise ValueError("readback does not match replay input")
    return "matched" if result.returncode == 0 else "inspect_findings"


def CaseKey(sample):
    return digest({k: v for k, v in sample["case"].items() if k != "id"})


def Cycle(config, limit):
    guard = config.parent
    stop = guard / "Stop.json"
    if stop.exists():
        return
    raw = ReadBytes(guard / "Status.json")
    snapshot = json.loads(raw)
    if (snapshot["status"] not in ("settled", "failed") or snapshot.get("pending_capture_batches") != 0
            or snapshot.get("reason") != "no eligible progress-qualified successor cohort"):
        return
    original = ReadBytes(config)
    settings = json.loads(original)
    reader, verifier, output = (Path(settings[k]).resolve(strict=True) for k in ("reader", "verifier", "output"))
    pins = settings["pins"]
    def validate():
        for name, root in (("reader", reader), ("runner", ROOT), ("verifier", verifier)):
            Clean(root, pins[name])
    validate()
    sys.path.insert(0, str(reader / "src"))
    import convert
    if not Path(convert.__file__).resolve().is_relative_to(reader / "src"):
        raise ValueError("wrong reader")
    lock = sqlite3.connect(output / "Owner.sqlite3", timeout=0)
    try:
        lock.execute("BEGIN EXCLUSIVE")
        groups, _, sources = Candidates(snapshot, None)
        index = {}
        jobs = []
        for i in range(max(map(len, groups.values()), default=0)):
            for feature, rows in sorted(groups.items()):
                if i >= len(rows):
                    continue
                row = rows[i]
                run, identity, sample, history = row
                checkpoint = None
                if sample["case"]["recipe"] in ("P02", "P03"):
                    if run not in index:
                        index[run] = Checkpoints(run)
                    choices = index[run][CaseKey(sample)]
                    checkpoint = choices[0] if len(choices) == 1 else "unavailable"
                key = digest(dict(pins=pins, source=SourceKey(row), checkpoint=checkpoint))
                jobs.append((key, row, checkpoint))
        progress = output / "Progress.json"
        state = dict(status="running", pid=os.getpid(), pins=pins, eligible=len(jobs), skipped=0,
                     replayed=0, files=0, unresolved=0, verified_cases=0, findings=0, held=0,
                     unavailable=0, native_acceptance="not_established", snapshot=sha256(raw).hexdigest(),
                     result_pins=sources)
        Publish(progress, state)
        for key, row, checkpoint in jobs:
            receipt = output / (key + ".json")
            if receipt.exists():
                previous = json.loads(ReadBytes(receipt))
                if previous["key"] != key or previous["pins"] != pins:
                    raise ValueError("wrong retained receipt")
                for name, expected in previous["reports"].items():
                    if Path(name).name != name or sha256(ReadBytes(output / name)).hexdigest() != expected:
                        raise ValueError("changed retained report")
                state["skipped"] += 1
                continue
            if limit and state["replayed"] + state["held"] >= limit:
                state["status"] = "bounded"
                break
            if stop.exists() or ReadBytes(guard / "Status.json") != raw or ReadBytes(config) != original:
                state["status"] = "stopped"
                break
            validate()
            entry = dict(key=key, pins=pins, source=SourceKey(row), reports={}, checkpoint=checkpoint,
                         feature=row[2]["feature"], measurement="outside_scope")
            token = uuid4().hex
            try:
                replay = Replay(*row)
                report = output / (token + ".replay.json")
                Publish(report, replay)
                entry["reports"][report.name] = sha256(ReadBytes(report)).hexdigest()
                state["files"] += len(replay["files"])
                state["unresolved"] += sum(f["status"] != "read" for f in replay["files"])
                if checkpoint == "unavailable":
                    entry["measurement"] = "unavailable"
                    state["unavailable"] += 1
                elif checkpoint:
                    target = output / (token + ".native.json")
                    outcome = Measure(verifier, reader, pins, row, checkpoint, target)
                    entry["reports"][target.name] = sha256(ReadBytes(target)).hexdigest()
                    entry["measurement"] = outcome
                    state["verified_cases" if outcome == "matched" else "findings"] += 1
                state["replayed"] += 1
            except (OSError, ValueError, TypeError, RuntimeError, KeyError, sqlite3.Error, subprocess.TimeoutExpired) as error:
                entry["error"] = str(error)
                state["held"] += 1
            validate()
            Publish(receipt, entry)
            state.update(updated=time.time(), last_receipt=receipt.name)
            Publish(progress, state)
        else:
            state["status"] = "drained"
        Publish(progress, state)
    finally:
        lock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("config", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("positive limit required")
    Cycle(args.config.resolve(strict=True), args.limit)
