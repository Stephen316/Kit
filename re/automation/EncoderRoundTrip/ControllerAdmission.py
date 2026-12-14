import json
from pathlib import Path
import sqlite3
import os
import secrets

from Investigator.Storage import digest, git, now, read, record
from Supervisor import lock
from Processes import process_start


def publish_raw(path, raw):
    temporary = path.with_name(".Admission-" + secrets.token_hex(16))
    with temporary.open("xb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())
    os.replace(temporary, path)


def custody(directory, shared):
    for path in directory.glob("Catalogue/NativeAttempts/*/Capture/*/Attached.json"):
        owner = read(path)
        if process_start(owner["pid"], live=True) == "windows:" + str(owner["created"]):
            raise ValueError("controller admission requires confirmed native owner exit")
    fixed = {}
    for name in ("ProgrammeCataloguePlan.json", "Catalogue/AuthoringPlan.json", "Catalogue/AuthoringRun.json",
                 "Catalogue/Supervisor.json", "Catalogue/Registry.json", "Catalogue/SolidWorksHost.json"):
        path = directory / name
        if path.is_file():
            fixed[name] = digest(path.read_bytes())
    retained = {}
    for pattern in ("CatalogueChunk*Receipt.json", "CatalogueChunk*Exit.json", "RepairQueue/*.json",
                    "Catalogue/NativeCheckpoints/**/*"):
        for path in directory.glob(pattern):
            if path.is_file():
                retained[str(path.relative_to(directory))] = digest(path.read_bytes())
    database = directory / "Catalogue/Store/ledger.sqlite3"
    jobs = []
    if database.is_file():
        with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
            jobs = [list(row) for row in db.execute("SELECT id,definition_hash,state,generation,attempts,result,receipt FROM jobs ORDER BY id")]
            if any(row[2] == "running" for row in jobs):
                raise ValueError("controller admission requires drained native and decoder leases")
    requests = {str(path.relative_to(shared)): digest(path.read_bytes()) for path in shared.rglob("Request.json")}
    return {"fixed": fixed, "retained": retained, "jobs": jobs, "requests": requests}


def verify_committed(directory, controller_root, plan_hash):
    binding_path = directory / "CapturePriorityController.json"
    if not binding_path.is_file():
        return
    current = read(binding_path)
    active = directory / "ActiveControllerAdmission.json"
    for prepared_path in directory.glob("ControllerAdmissions/*/Prepared.json"):
        prepared = read(prepared_path)
        committed = prepared_path.parent / "Receipt.json"
        if current == prepared["expected_controller"] and (not committed.is_file() or not active.is_file() or read(active) != read(committed)):
            raise ValueError("prepared controller admission requires its exact descriptor replay before resume")
    if not active.is_file():
        return
    receipt = read(active)
    committed = directory / "ControllerAdmissions" / receipt["admission_sha256"] / "Receipt.json"
    if (not committed.is_file() or read(committed) != receipt or receipt["controller_sha256"] != digest(binding_path.read_bytes())
            or receipt["plan_sha256"] != plan_hash or not receipt.get("prior_requests_preserved")
            or receipt.get("native_before_sha256") != receipt.get("native_after_sha256")
            or current["controller_root"] != str(controller_root) or current["controller_revision"] != git(controller_root, "rev-parse", "HEAD")):
        raise ValueError("controller admission has no consistent committed custody receipt")


def native_custody(value):
    return {key: value[key] for key in ("fixed", "retained", "jobs")}


def preserves(before, after):
    return native_custody(before) == native_custody(after) and all(
        after["requests"].get(path) == pin for path, pin in before["requests"].items())


def admit(directory, root, controller_root, plan_hash, previous, descriptor_path, descriptor_sha256):
    path = Path(descriptor_path).resolve(strict=True)
    if digest(path.read_bytes()) != descriptor_sha256:
        raise ValueError("controller admission descriptor changed")
    authority = read(path)
    required = {"schema", "plan_sha256", "previous_controller_sha256", "controller_root", "controller_revision",
                "native_root", "native_revision", "shared_ledger", "ledger_role", "authorization", "policy"}
    if set(authority) - {"supervisor_overlay"} != required or authority["schema"] != 1:
        raise ValueError("invalid controller admission fields")
    original_path = directory / "CapturePriorityController.json"
    folder = directory / "ControllerAdmissions" / descriptor_sha256
    prepared_path = folder / "Prepared.json"
    original_raw = original_path.read_bytes()
    original = json.loads(original_raw)
    if digest(original_raw) != authority["previous_controller_sha256"] and prepared_path.is_file():
        prepared = read(prepared_path)
        if original != prepared["expected_controller"]:
            raise ValueError("interrupted admission conflicts with another controller")
        original_raw = bytes.fromhex(prepared["previous_controller_hex"])
        original = json.loads(original_raw)
    expected = {**original, "controller_root": str(controller_root), "controller_revision": git(controller_root, "rev-parse", "HEAD")}
    if (authority["plan_sha256"] != plan_hash or authority["previous_controller_sha256"] != digest(original_raw)
            or any(authority[key] != expected[key] for key in ("controller_root", "controller_revision", "native_root", "native_revision"))
            or Path(authority["native_root"]).resolve() != root.resolve()
            or authority["native_revision"] != git(root, "rev-parse", "HEAD")
            or authority["policy"] != {"always_keep_useful_native_work": True}
            or not isinstance(authority["authorization"], str) or not authority["authorization"].strip()):
        raise ValueError("controller admission does not bind this checkpoint and exact source")
    control = directory / "ProgrammeCatalogueControl.json"
    settled = previous and (previous.get("status") == "paused" or (
        previous.get("status") in {"blocked", "failed", "completed"} and previous.get("catalogue_result_sha256")
        and previous.get("child_exit_sha256")))
    if not control.is_file() or read(control).get("action") != "pause" or not settled:
        raise ValueError("controller admission requires a sealed graceful pause")
    overlay = authority.get("supervisor_overlay")
    if overlay is not None and overlay != {"root": str(controller_root), "revision": expected["controller_revision"],
                                          "native_worker_revision": expected["native_revision"]}:
        raise ValueError("supervisor overlay must bind this exact controller source and unchanged native workers")
    shared = Path(authority["shared_ledger"]).resolve(strict=True)
    plan = read(directory / "ProgrammeCataloguePlan.json")
    if plan.get("codex_repair"):
        from EncoderRoundTrip.CatalogueProgramme import repair_directory
        context = original.get("repair_context") or {}
        canonical = Path(context["state"]).resolve() if context.get("state") else repair_directory(directory, plan).resolve()
        if shared != canonical or authority["ledger_role"] != "programme_repair":
            raise ValueError("controller admission does not own the original programme repair ledger")
        for entry_path in (directory / "RepairQueue").glob("*.json"):
            entry = read(entry_path)
            if "repair_state" in entry and Path(entry["repair_state"]).resolve() != canonical:
                raise ValueError("repair queue differs from its original programme ledger")
    elif authority["ledger_role"] != "investigator_only":
        raise ValueError("a programme without repairs may bind only an explicitly labelled investigator ledger")
    descriptor = lock(shared / "Repair.lock")
    try:
        current = custody(directory, shared)
        recovery = None
        if overlay is not None:
            from EncoderRoundTrip.SupervisorRecovery import admit_recovery
            recovery = admit_recovery(directory, previous)
        before = read(folder / "Before.json") if prepared_path.exists() else current
        if not preserves(before, current):
            raise ValueError("prepared admission checkpoint changed before recovery")
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
        publish_raw(folder / "Authority.json", path.read_bytes())
        publish_raw(folder / "PreviousController.json", original_raw)
        if not prepared_path.exists():
            record(folder / "Before.json", before)
            record(prepared_path, {"expected_controller": expected, "previous_controller_hex": original_raw.hex()})
        record(original_path, expected)
        after = custody(directory, shared)
        if not preserves(current, after):
            publish_raw(original_path, original_raw)
            raise ValueError("checkpoint custody changed during controller admission")
        receipt = {"schema": 1, "admission_sha256": descriptor_sha256, "plan_sha256": plan_hash,
                   "controller_sha256": digest(original_path.read_bytes()), "before_sha256": digest(before),
                   "after_sha256": digest(after), "policy": authority["policy"], "admitted_at": now(),
                   "native_executor_changed": False, "completed_recaptures": 0}
        receipt["ledger_role"] = authority["ledger_role"]
        if overlay is not None:
            receipt["supervisor_overlay"] = overlay
            receipt["supervisor_recovery"] = recovery
        receipt.update(native_before_sha256=digest(native_custody(before)), native_after_sha256=digest(native_custody(after)),
                       prior_requests_preserved=True,
                       appended_requests={path: pin for path, pin in after["requests"].items() if path not in before["requests"]})
        record(folder / ("RecoveryAdditions-" + digest(receipt["appended_requests"]) + ".json"), receipt["appended_requests"])
        record(folder / "Receipt.json", receipt)
        record(directory / "ActiveControllerAdmission.json", receipt)
        return receipt
    finally:
        os.close(descriptor)
