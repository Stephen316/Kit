# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
from hashlib import sha256
import json
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from FailureRecovery.Fingerprints import SourceFingerprint
from FailureRecovery.CheckpointProof import CheckpointProof
from FailureRecovery.Store import PutBytes
from Records import digest, read_record


def TreePins(directory):
    root = Path(directory).resolve(strict=True)
    result = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(root):
            raise ValueError("sealed capture contains an escaping path")
        if path.is_file():
            result.append(
                {
                    "path": path.relative_to(root).as_posix(),
                    "sha256": sha256(path.read_bytes()).hexdigest(),
                    "size_bytes": path.stat().st_size,
                }
            )
    return result


def PrepareCaptureSeal(ledger, root, job):
    bundle = job["inputs"]["bundle"]
    dependency = bundle["dependency"]
    row = ledger.db.execute(
        "SELECT state,result,receipt,definition,fingerprint FROM jobs WHERE id=?",
        (dependency,),
    ).fetchone()
    if row is None or row["state"] != "completed":
        raise ValueError("decode replay requires its completed native capture")
    for pin in (row["result"], row["receipt"]):
        ledger.objects.verify(pin)
    accepted = read_record(ledger.objects.path(row["result"]))
    records = accepted["result"]["records"]
    validator = SourceFingerprint(root, "native_validator")
    capture_pins = {item["path"]: item["sha256"] for item in records["source_pins"]}
    dependencies = [
        item
        for item in validator["files"]
        if item["path"] != "re/automation/FailureRecovery/Fingerprints.py"
    ]
    if len(capture_pins) != len(records["source_pins"]) or any(
        capture_pins.get(item["path"]) != item["sha256"] for item in dependencies
    ):
        raise ValueError(
            "canonical native validator, specification or control differs from captured source pins"
        )
    cases = [
        value
        for value in records["cases"].values()
        if value.get("bundle_artifact") == bundle["artifact"]
        and value.get("native_verified") is True
    ]
    if len(cases) != 1:
        raise ValueError(
            "replay requires exactly one independently native-qualified case"
        )
    report_pin = accepted["output_artifacts"]["report"]["sha256"]
    ledger.objects.verify(report_pin)
    report_bytes = ledger.objects.path(report_pin).read_bytes()
    if len(report_bytes) > 16 * 1024 * 1024:
        raise ValueError("native report exceeds its canonical decoder budget")
    report = json.loads(report_bytes)
    selected = [value for value in report["cases"] if value["case"] == cases[0]["case"]]
    if len(selected) != 1:
        raise ValueError("sealed native report case is ambiguous")
    selected = selected[0]
    directory = Path(selected["archives"][0]["path"]).parent.parent
    before = TreePins(directory)
    verified = VerifySolid(selected["case"], directory)
    checkpoint = CheckpointProof(root, records, selected, verified)
    compared = verified if checkpoint is None else {**verified, "desktop_checkpoint": checkpoint["checkpoint"]}
    if compared != {
        key: value for key, value in selected.items() if key != "native_batch"
    }:
        raise ValueError(
            "canonical fresh native qualification differs from retained report"
        )
    after = TreePins(directory)
    if before != after:
        raise ValueError("native capture changed during canonical revalidation")
    for item in accepted["output_artifacts"].values():
        if ledger.objects.verify(item["sha256"]) != item["size_bytes"]:
            raise ValueError("native capture artifact size differs")
    seal = {
        "schema": 2,
        "capture_job": dependency,
        "capture_result": row["result"],
        "capture_receipt": row["receipt"],
        "capture_definition": digest(__import__("json").loads(row["definition"])),
        "capture_fingerprint": row["fingerprint"],
        "bundle_role": bundle["artifact"],
        "report_sha256": report_pin,
        "bundle_sha256": accepted["output_artifacts"][bundle["artifact"]]["sha256"],
        "directory": str(directory),
        "tree": before,
        "validator": validator,
        "capture_validator_pins": dependencies,
        "qualified_report_sha256": digest(verified),
        "checkpoint_provenance": None if checkpoint is None else ledger.objects.put_record(checkpoint),
        "checkpoint_record": None if checkpoint is None else PutBytes(ledger.objects, Path(checkpoint["checkpoint_path"]).read_bytes()),
        "case": selected["case"],
        "state": "native_qualified",
        "portable_complete": False,
        "decode_state": "unresolved",
    }
    artifact = ledger.objects.put_record(seal)
    return artifact, seal


def PublishCaptureSeal(ledger, artifact, seal):
    row = ledger.db.execute(
        "SELECT state,result,receipt,definition,fingerprint FROM jobs WHERE id=?",
        (seal["capture_job"],),
    ).fetchone()
    if (row is None or row["state"] != "completed"
            or row["result"] != seal["capture_result"]
            or row["receipt"] != seal["capture_receipt"]
            or digest(json.loads(row["definition"])) != seal["capture_definition"]
            or row["fingerprint"] != seal["capture_fingerprint"]):
        raise ValueError("native capture changed before replay admission")
    ledger.db.execute(
        "INSERT OR IGNORE INTO native_capture_seals VALUES (?,?,?,?,?)",
        (
            artifact,
            seal["capture_job"],
            seal["bundle_role"],
            seal["validator"]["source_sha256"],
            artifact,
        ),
    )
    return artifact


def SealCapture(ledger, root, job):
    artifact, seal = PrepareCaptureSeal(ledger, root, job)
    return PublishCaptureSeal(ledger, artifact, seal)


def CheckSeal(root, store, pin, packet):
    store.objects.verify(pin)
    seal = read_record(store.objects.path(pin))
    if seal.get("schema") != 2:
        raise ValueError(
            "native capture seal predates captured validator-source binding"
        )
    inputs = packet["inputs"]
    expected = {
        "native.accepted": seal["capture_result"],
        "native.report": seal["report_sha256"],
        "bundle": seal["bundle_sha256"],
    }
    if any(
        inputs.get(role, {}).get("sha256") != value for role, value in expected.items()
    ):
        raise ValueError(
            "staged replay artifacts differ from their native capture seal"
        )
    if packet["dependencies"].get(seal["capture_job"]) != {
        "receipt": seal["capture_receipt"],
        "result": seal["capture_result"],
    }:
        raise ValueError(
            "staged replay dependency differs from its native capture seal"
        )
    current = store.db.execute(
        "SELECT state,result,receipt,definition,fingerprint FROM jobs WHERE id=?",
        (seal["capture_job"],),
    ).fetchone()
    if (
        current is None
        or current["state"] != "completed"
        or (
            current["result"],
            current["receipt"],
            current["fingerprint"],
            digest(json.loads(current["definition"])),
        )
        != (
            seal["capture_result"],
            seal["capture_receipt"],
            seal["capture_fingerprint"],
            seal["capture_definition"],
        )
    ):
        raise ValueError("native capture controller identity changed after sealing")
    if (
        seal["validator"] != SourceFingerprint(root, "native_validator")
        or TreePins(seal["directory"]) != seal["tree"]
    ):
        raise ValueError(
            "sealed native capture source, control, owner or archive changed"
        )
    verified = VerifySolid(seal["case"], seal["directory"])
    if (
        digest(verified) != seal["qualified_report_sha256"]
        or TreePins(seal["directory"]) != seal["tree"]
    ):
        raise ValueError("sealed native capture failed canonical qualification")
    capture = read_record(store.objects.path(seal["capture_result"]))
    report_bytes = store.objects.path(seal["report_sha256"]).read_bytes()
    if len(report_bytes) > 16 * 1024 * 1024:
        raise ValueError("native report exceeds its canonical decoder budget")
    selected = [value for value in json.loads(report_bytes)["cases"] if value["case"] == seal["case"]]
    if len(selected) != 1:
        raise ValueError("sealed checkpoint report case is ambiguous")
    proof_pin = seal.get("checkpoint_provenance")
    raw_pin = seal.get("checkpoint_record")
    if proof_pin is not None:
        store.objects.verify(proof_pin)
        store.objects.verify(raw_pin)
    checkpoint = CheckpointProof(root, capture["result"]["records"], selected[0], verified)
    if checkpoint is None:
        if proof_pin is not None or raw_pin is not None:
            raise ValueError("sealed checkpoint provenance no longer matches its report")
    elif (proof_pin is None or raw_pin != checkpoint["checkpoint_raw_sha256"]
          or read_record(store.objects.path(proof_pin)) != checkpoint):
        raise ValueError("sealed checkpoint provenance changed after validation")
    return seal
