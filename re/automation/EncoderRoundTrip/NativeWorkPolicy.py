from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from threading import Event, Thread
import time

from Investigator.Storage import digest, now, read, record
from Processes import process_start


def publish(directory, plan_hash, controller, terminal_result=None):
    catalogue = directory / "Catalogue"
    counts = {}
    database = catalogue / "Store/ledger.sqlite3"
    if database.is_file():
        with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1) as db:
            for kind, state, count in db.execute("SELECT kind,state,COUNT(*) FROM jobs GROUP BY kind,state"):
                stage = "native" if kind.startswith("capture.") else "decoder"
                counts.setdefault(stage, {})[state] = counts.setdefault(stage, {}).get(state, 0) + count
    telemetry = []
    attachments = {}
    for attachment_path in catalogue.glob("NativeAttempts/*/Capture/*/Attached.json"):
        try:
            attachment = read(attachment_path)
            attachments[(attachment["pid"], "windows:" + str(attachment["created"]))] = digest(attachment_path.read_bytes())
        except (OSError, ValueError, KeyError):
            continue
    for path in catalogue.glob("NativeAttempts/*/Capture/DesktopUtilization.jsonl"):
        try:
            with path.open("rb") as source:
                source.seek(max(0, path.stat().st_size - 128 * 1024))
                lines = source.read().splitlines()
            if lines:
                row = json.loads(lines[-1])
                fresh = time.time() - path.stat().st_mtime <= 5
                owned = []
                for process in row.get("owned_processes", []):
                    identity = process_start(process["pid"], live=True)
                    key = (process["pid"], identity)
                    if fresh and process.get("kind") == "work" and process.get("native_startup_state") == "attached" and key in attachments:
                        owned.append({**process, "process_start": identity, "attachment_sha256": attachments[key]})
                telemetry.append({"path": str(path.relative_to(directory)), "sha256": digest(lines[-1] + b"\n"),
                    "native_admission": row.get("native_admission"), "owned_processes": owned, "fresh": fresh,
                    "native_starting": row.get("native_starting"), "waiting_work": row.get("waiting_work"),
                    "admitted_work": len(owned), "available_physical_bytes": row.get("available_physical_bytes"),
                    "available_commit_bytes": row.get("available_commit_bytes"),
                    "estimates": row.get("native_resource_estimates", []),
                    "sharing_cooldown_remaining_seconds": row.get("sharing_cooldown_remaining_seconds", 0),
                    "native_retry_cooldown_remaining_seconds": row.get("native_retry_cooldown_remaining_seconds", 0)})
        except (OSError, ValueError, IndexError):
            continue
    running = sum(row.get("admitted_work", 0) for row in telemetry)
    pending = counts.get("native", {}).get("queued", 0) + counts.get("native", {}).get("running", 0)
    waiting = counts.get("native", {}).get("waiting_application", 0)
    reason = "useful_native_work_active" if running else "no_eligible_native_jobs_in_current_checkpoint"
    resource_blockers = []
    if waiting and not running and database.is_file():
        from EncoderRoundTrip.SupervisorRecovery import withdrawal
        resource_blockers = withdrawal(directory)
        reason = "native_application_wait_requires_recorded_outcome_review"
        if any(row['withdrawn'] for row in resource_blockers):
            reason = "native_application_resource_withdrawn_requires_receipt_bound_recovery"
        if any(row['withdrawn'] and row['verified_expired_lease'] for row in resource_blockers):
            reason = "expired_native_lease_requires_verified_supervisor_recovery"
    if pending and not running:
        reason = "native_batch_preparation_or_confirmed_owned_cleanup"
        for row in telemetry:
            if not row["fresh"]:
                continue
            if row["native_starting"]:
                reason = "native_startup_admission"
            elif row["sharing_cooldown_remaining_seconds"] or row["native_retry_cooldown_remaining_seconds"]:
                reason = "recorded_native_resource_backoff"
            elif row["waiting_work"]:
                reason = "fresh_process_canary_or_ready_verifier_admission"
                for estimate in row["estimates"]:
                    if row["available_physical_bytes"] < 2 * 1024**3 + estimate["estimated_working_set_bytes"]:
                        reason = "physical_memory_headroom"
                    elif row["available_commit_bytes"] < 2 * 1024**3 + estimate["estimated_commit_bytes"]:
                        reason = "commit_headroom"
    terminal_result = terminal_result or {}
    terminal_status = terminal_result.get("status")
    if terminal_result.get("quarantined_native_chunk"):
        reason = "unchanged_native_no_progress_quarantined"
    elif terminal_status in {"paused", "stopped"}:
        reason = "explicit_checkpoint_" + terminal_status
    elif terminal_status == "failed" and pending:
        reason = "exited_worker_requires_checkpoint_recovery"
    record(directory / "NativeWorkPolicy.json", {"schema": 1, "plan_sha256": plan_hash,
        "controller": controller, "updated_at": now(), "always_keep_useful_native_work": True,
        "native_waits_for_decoder_or_model": False, "stage_counts": counts,
        "native_activity": telemetry, "reason": reason,
        "terminal_status": terminal_status,
        "native_resource_blockers": resource_blockers,
        "quarantined_native_chunk": bool(terminal_result.get("quarantined_native_chunk")),
        "sealed_blocked_reason": terminal_result.get("blocked_reason"),
        "recovery": "exited workers retain checkpoint receipts and resume pending jobs; unchanged stalled items remain quarantined"})


@contextmanager
def observe(directory, plan_hash, controller):
    stopped = Event()
    def watch():
        while not stopped.is_set():
            try:
                publish(directory, plan_hash, controller)
            except (OSError, ValueError, sqlite3.Error) as error:
                record(directory / "NativeWorkPolicyError.json", {"error_class": type(error).__name__, "updated_at": now()})
            stopped.wait(1)
    worker = Thread(target=watch, name="native-work-policy", daemon=True)
    worker.start()
    try:
        yield
    finally:
        stopped.set()
        worker.join(timeout=3)
