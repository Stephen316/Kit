# SPDX-License-Identifier: MIT
"""Reuse a measured P04 replay only while its retained evidence still matches."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from NativeAcceptance.Records import ReadBytes, WriteJson
from OperationFields import Require
from Records import digest
from ReplayRetained import Candidates, Object, Result, SourceKey
from RetainedCycle import Clean, ROOT
from VerifyRules import CheckFrozen


def CaptureBundle(row):
    run, identity, sample, history = row
    store = run / "Store"
    result = Result(store, history["jobs"][0], "capture.catalogue.solidworks.batch")
    records = result["result"]["records"]
    proof = records["cases"][identity]
    case = digest(proof["case"])
    Require(proof["native_verified"] is True and proof["verification_mode"] == "fresh_process"
            and identity == "solidworks:" + case[:16]
            and sample["case"] == dict(proof["case"], id=case[:16]), "wrong cached cut capture proof")
    role = proof["bundle_artifact"]
    descriptor = result["output_artifacts"][role]
    artifact = Object(store, descriptor["sha256"], 256 * 1024 * 1024)
    Require(len(artifact) == descriptor["size_bytes"] and proof["archives"] == records["bundles"][role],
            "changed cut capture bundle")
    return case, descriptor["sha256"]


def CheckpointPins(run, requested):
    matched = {}
    for path in run.glob("NativeCheckpoints/*/*.json"):
        checkpoint = json.loads(ReadBytes(path))
        outcomes = checkpoint["outcomes"]
        if checkpoint["exhausted"] is not None or len(outcomes) != 1:
            continue
        case, = outcomes
        if case not in requested or outcomes[case] is not None:
            continue
        Require(case not in matched and path.resolve(strict=True) == path and path.stem == digest(checkpoint),
                "changed or ambiguous cut checkpoint")
        name, = [name for name in checkpoint["files"] if name.endswith("/measurements.json")]
        measurement = (run / checkpoint["capture"] / name).resolve(strict=True)
        Require(measurement.is_relative_to(run.resolve(strict=True)), "cut measurement path escaped run")
        pin = sha256(ReadBytes(measurement)).hexdigest()
        Require(pin == checkpoint["files"][name], "changed cut measurements")
        matched[case] = [path.stem, pin]
    Require(matched.keys() == requested, "missing cut checkpoints")
    return matched


def EvidenceKey(revision, baseline, record, reference):
    status = Path(record["supervisor"]).parent / "Status.json"
    frozen = ReadBytes(status)
    snapshot = sha256(frozen).hexdigest()
    Require(snapshot == record["registry"]["snapshot"], "changed cut replay snapshot")
    groups, _, reports = Candidates(json.loads(frozen), None)
    sources, requests = [], {}
    for group in groups.values():
        for row in group:
            if row[2]["case"]["recipe"] != "P04":
                continue
            case, bundle = CaptureBundle(row)
            run = row[0]
            requests.setdefault(run, set()).add(case)
            sources.append((run, case, bundle, SourceKey(row)))
    Require(sources, "missing retained cut evidence")
    checkpoints = {run: CheckpointPins(run, cases) for run, cases in requests.items()}
    roster = [[str(run), case, bundle, source, *checkpoints[run][case]]
              for run, case, bundle, source in sources]
    Require(ReadBytes(status) == frozen, "cut replay snapshot changed during verification")
    return digest(dict(
        version=1, revision=revision, baseline=baseline, reference=reference, snapshot=snapshot,
        runtime=list(sys.version_info[:3]), reports=reports, sources=roster,
    ))


def CachedCutReplay(args, baseline, record, reference, *, directory, run_replay, validate):
    folder = Path(directory)
    Require(folder.is_absolute() and folder.resolve() == folder, "redirected or relative cut cache directory")
    folder.mkdir(parents=True, exist_ok=True)
    Require(folder.resolve(strict=True) == folder, "redirected cut cache directory")
    Clean(ROOT, args.revision)
    CheckFrozen(record)
    key = EvidenceKey(args.revision, baseline, record, reference)
    path = folder / (key + ".json")

    def Load():
        try:
            packet = json.loads(ReadBytes(path, 16 * 1024 * 1024))
        except FileNotFoundError:
            return None
        Require(packet["key"] == key, "cut replay cache key changed")
        raw = json.dumps(packet["report"], sort_keys=True, allow_nan=False).encode()
        Require(sha256(raw).hexdigest() == packet["sha256"], "cut replay cache content changed")
        return raw

    raw = Load()
    if raw is not None:
        return validate(raw), raw, dict(status="hit", input=key)

    raw = run_replay()
    report = validate(raw)
    Require(EvidenceKey(args.revision, baseline, record, reference) == key,
            "cut evidence changed while replaying archives")
    existing = Load()
    Require(existing is None or existing == raw, "conflicting cut replay cache report")
    if existing is None:
        WriteJson(path, dict(key=key, sha256=sha256(raw).hexdigest(), report=report))
    Require(Load() == raw, "cut replay cache report changed during publication")
    return report, raw, dict(status="stored", input=key)
