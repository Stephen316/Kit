import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from ApplicationWorkers.ApplicationProtocol import write_new
from Sessions import write_private
from SolidworksCatalogueChunk import ENVIRONMENT as CHUNK_ENVIRONMENT
from SolidworksCatalogueChunk import TERMINAL as TERMINAL_CASE_JOBS
from Supervisor import lock


PLAN = "ProgrammeCataloguePlan.json"
RESULT = "ProgrammeCatalogueResult.json"
REQUEST = "ProgrammeCatalogueControl.json"
STOP = "ProgrammeCatalogueStop.json"


def read(path):
    return json.loads(path.read_bytes())


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def revision(root):
    return subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True, timeout=15
    ).strip()


def request(directory, action):
    write_private(directory / (STOP if action == "stop" else REQUEST), {"action": action})


def requested_action(directory):
    if (directory / STOP).exists():
        return "stop"
    control = directory / REQUEST
    return read(control)["action"] if control.exists() else None


def run_chunk(root, directory, seconds, arguments, chunk, invocation_directory, case_limit):
    catalogue = directory / "Catalogue"
    pause_file = catalogue / "CataloguePause.json"
    command = [
        sys.executable, "-B", str(root / "re/automation/InferenceGrid/RunFeatureCatalogue.py"),
        "--directory", str(catalogue), "--batch-format", "solidworks",
        "--max-seconds", "86400", *arguments,
    ]
    active = directory / "ActiveControllerAdmission.json"
    if active.is_file() and read(active).get("supervisor_overlay"):
        admission = read(active)
        overlay = admission["supervisor_overlay"]
        from EncoderRoundTrip.SupervisorRecovery import pending_recovery
        recovery_args = ["--native-ready"] if pending_recovery(directory, admission) else []
        command = [sys.executable, "-B", str(Path(overlay["root"]) / "re/automation/EncoderRoundTrip/SupervisorOverlayWorker.py"),
                   "--native-root", str(root), "--admission", str(active), "--admission-sha256", sha256(active.read_bytes()),
                   "--", *command[3:], *recovery_args]
    log_path = directory / f"CatalogueChunk{chunk:06}.log"
    environment = {**os.environ}
    if active.is_file() and read(active).get('supervisor_overlay'):
        environment['KIT_SUPERVISOR_OVERLAY_CHUNK']=str(chunk)
    environment.pop(CHUNK_ENVIRONMENT, None)
    if case_limit is not None:
        gate = directory / f"CatalogueChunk{chunk:06}Cases.json"
        write_new(gate, json.dumps({"store": str(catalogue / "Store"), "case_limit": case_limit}).encode())
        environment[CHUNK_ENVIRONMENT] = str(gate)
    started = time.monotonic()
    budget_reached = False
    with log_path.open("xb") as log:
        with subprocess.Popen(
            command, cwd=invocation_directory, stdin=subprocess.DEVNULL, stdout=log, env=environment,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
            start_new_session=sys.platform != "win32",
        ) as child:
            while True:
                try:
                    budget_reached = budget_reached or time.monotonic() - started >= seconds
                    if (budget_reached or requested_action(directory)) and catalogue.is_dir() and not pause_file.exists():
                        write_private(pause_file, {"paused": True})
                    exit_code = child.wait(timeout=1)
                    break
                except subprocess.TimeoutExpired:
                    continue
                except KeyboardInterrupt:
                    if not requested_action(directory):
                        request(directory, "pause")
    return exit_code, round(time.monotonic() - started, 3), budget_reached


def progress_signature(report):
    return {
        key: report.get(key)
        for key in ("plan_sha256", "features", "counts")
    } | {"native_verified_samples": report.get("native_verified_samples"), "scopes": {
        scope: (value.get("status"), [(job.get("id"), job.get("state"), job.get("attempts"), job.get("generation")) for job in value.get("jobs", [])])
        for scope, value in (report.get("scopes") or report.get("samples") or {}).items()
    }}


def child_report(directory, chunk, exit_code, *, preserve_failed=False):
    source = directory / "Catalogue" / "CatalogueResult.json"
    log_path = directory / f"CatalogueChunk{chunk:06}.log"
    if (exit_code not in (0, 2) and not (preserve_failed and exit_code == 1)) or not source.is_file():
        return None, {}
    data = source.read_bytes()
    report = json.loads(data)
    if exit_code == 1 and report.get("status") != "failed":
        raise ValueError("a failed catalogue child must publish a failed report")
    with log_path.open(encoding="utf-8") as log:
        published = json.load(log)
    if published.pop("result", None) != str(source) or published != report:
        raise ValueError(f"catalogue chunk {chunk} report differs from the child result")
    return data, report


def latest_result(directory, plan_hash):
    result_path = directory / RESULT
    result = read(result_path) if result_path.exists() else None
    if result is not None and result.get("plan_sha256") != plan_hash:
        raise ValueError("catalogue programme result does not match its saved plan")
    receipts = sorted(directory.glob("CatalogueChunk*Receipt.json"))
    if not receipts:
        return result
    receipt = read(receipts[-1])
    index = receipt["chunk"]
    snapshot = receipt["catalogue_result"]
    selected_sha256 = receipt.get("case_selection_sha256")
    exit_sha256 = receipt.get("child_exit_sha256")
    if (
        receipt.get("schema") != 1 or receipt.get("plan_sha256") != plan_hash
        or receipts[-1].name != f"CatalogueChunk{index:06}Receipt.json"
        or (snapshot is None and receipt["catalogue_result_sha256"] is not None)
        or (snapshot is not None and (
            snapshot != f"CatalogueChunk{index:06}.json"
            or sha256((directory / snapshot).read_bytes()) != receipt["catalogue_result_sha256"]
        ))
        or (selected_sha256 is not None and sha256(
            (directory / f"CatalogueChunk{index:06}Cases.json").read_bytes()
        ) != selected_sha256)
        or (exit_sha256 is not None and sha256(child_exit_path(directory, index).read_bytes()) != exit_sha256)
    ):
        raise ValueError("catalogue programme receipt or snapshot does not match its saved plan")
    if result is None or result.get("chunk", 0) < index:
        write_private(result_path, receipt)
        return receipt
    if result.get("chunk", 0) != index or any(
        result.get(key) != value for key, value in receipt.items() if key != "status"
    ):
        raise ValueError("catalogue programme result differs from its latest sealed receipt")
    if result.get("repair_waiting") and result["status"] == "blocked":
        return receipt
    if result["status"] != receipt["status"] and result["status"] not in {"paused", "stopped"}:
        raise ValueError("catalogue programme result has an inconsistent status")
    return result


def authoring_work_exhausted(report):
    samples = report.get("samples")
    return bool(samples) and all(
        sample.get("jobs") and all(job["state"] in TERMINAL_CASE_JOBS for job in sample["jobs"])
        for sample in samples.values()
    )


def chunk_report(directory, plan_hash, chunk, exit_code, elapsed, budget_reached, *, recovery=False, preserve_failed=False):
    error = None
    try:
        data, report = child_report(directory, chunk, exit_code, preserve_failed=preserve_failed)
    except (OSError, ValueError, TypeError) as failure:
        data, report = None, {}
        error = str(failure)
    published_digest = sha256(data) if data is not None else None
    action = requested_action(directory)
    if report.get("status") not in {"paused", "coverage_incomplete", "completed"}:
        status = "failed"
    elif report["status"] == "completed":
        status = "completed"
    elif action is not None:
        status = {"pause": "paused", "stop": "stopped"}[action]
    elif budget_reached and report["status"] == "paused":
        status = "coverage_incomplete"
    else:
        status = report["status"]
    blocked_reason = None
    if status == "coverage_incomplete" and authoring_work_exhausted(report):
        status = "blocked"
        blocked_reason = "authoring jobs are settled with unresolved coverage"
    snapshot = None
    if data is not None:
        snapshot = f"CatalogueChunk{chunk:06}.json"
        path = directory / snapshot
        if recovery and path.exists():
            if path.read_bytes() != data:
                raise ValueError(f"{snapshot} differs from the recovered child report")
        else:
            write_new(path, data)
    gate_path = directory / f"CatalogueChunk{chunk:06}Cases.json"
    gate_data = gate_path.read_bytes() if gate_path.is_file() else None
    gate = json.loads(gate_data) if gate_data is not None else None
    record = {
        "schema": 1, "plan_sha256": plan_hash, "chunk": chunk, "status": status,
        "catalogue_status": report.get("status"), "catalogue_exit_code": exit_code,
        "elapsed_seconds": elapsed, "budget_reached": budget_reached,
        "catalogue_result": snapshot,
        "catalogue_result_sha256": published_digest,
        "progress_sha256": sha256(json.dumps(progress_signature(report), sort_keys=True).encode()),
        **({"blocked_reason": blocked_reason} if blocked_reason else {}),
        **({
            "case_limit": gate["case_limit"], "selected_cases": len(gate.get("cases", [])),
            "case_selection_sha256": sha256(gate_data),
        } if gate is not None else {}),
        **({"error": error} if error else {}),
    }
    return record


def seal_chunk(directory, record, previous):
    if (
        record["status"] == "coverage_incomplete" and previous
        and not record["budget_reached"]
        and record["progress_sha256"] == previous.get("progress_sha256")
    ):
        record["status"] = "blocked"
    record["directory"] = str(directory)
    chunk = record["chunk"]
    write_new(
        directory / f"CatalogueChunk{chunk:06}Receipt.json",
        (json.dumps(record, sort_keys=True) + "\n").encode(),
    )
    write_private(directory / RESULT, record)


def child_exit_path(directory, chunk):
    return directory / f"CatalogueChunk{chunk:06}Exit.json"


def is_sealed_result(directory, plan_hash, digest):
    for path in directory.glob("CatalogueChunk*Receipt.json"):
        receipt = read(path)
        index = receipt.get("chunk")
        if type(index) is not int or receipt.get("schema") != 1 or receipt.get("plan_sha256") != plan_hash:
            continue
        snapshot = f"CatalogueChunk{index:06}.json"
        if (
            receipt.get("catalogue_result_sha256") == digest
            and path.name == f"CatalogueChunk{index:06}Receipt.json"
            and receipt.get("catalogue_result") == snapshot
            and sha256((directory / snapshot).read_bytes()) == digest
        ):
            return True
    return False


def recover_unsealed_chunk(directory, plan_hash, previous):
    last = previous.get("chunk", 0) if previous else 0
    unsealed = sorted(
        path for path in directory.glob("CatalogueChunk*.log")
        if path.name[14:-4].isdigit() and int(path.name[14:-4]) > last
    )
    source = directory / "Catalogue" / "CatalogueResult.json"
    if not unsealed:
        if source.is_file():
            digest = sha256(source.read_bytes())
            if not is_sealed_result(directory, plan_hash, digest):
                return {"status": "blocked", "directory": str(directory),
                        "blocked_reason": "the current CatalogueResult.json has no sealed chunk receipt or recoverable log; confirm the catalogue child has exited and replay the retained result using --repair-saved in a new directory"}
        return None

    log = unsealed[-1]
    chunk = int(log.name[14:-4])
    exit_path = child_exit_path(directory, chunk)
    try:
        if len(unsealed) != 1:
            raise ValueError("multiple unsealed native chunk logs")
        exit_data = exit_path.read_bytes()
        exit_receipt = json.loads(exit_data)
        if (
            exit_receipt["schema"] != 1 or exit_receipt["plan_sha256"] != plan_hash
            or exit_receipt["chunk"] != chunk
            or type(exit_receipt["exit_code"]) is not int
            or type(exit_receipt["elapsed_seconds"]) not in {int, float}
            or not 0 <= exit_receipt["elapsed_seconds"] < float("inf")
            or type(exit_receipt["budget_reached"]) is not bool
        ):
            raise ValueError("child exit record does not match the saved plan and log")
        record = chunk_report(
            directory, plan_hash, chunk, exit_receipt["exit_code"],
            exit_receipt["elapsed_seconds"], exit_receipt["budget_reached"], recovery=True,
            preserve_failed=(directory/'ActiveControllerAdmission.json').is_file(),
        )
        overlay_active=(directory/'ActiveControllerAdmission.json').is_file() and read(directory/'ActiveControllerAdmission.json').get('supervisor_overlay')
        if record["catalogue_result_sha256"] is None and not (overlay_active and exit_receipt['exit_code']==1):
            raise ValueError(record.get("error", "child exit has no matching published result"))
        record["child_exit_sha256"] = sha256(exit_data)
        from EncoderRoundTrip.SupervisorRecovery import annotate
        annotate(directory,record)
    except (OSError, ValueError, TypeError, KeyError) as error:
        return {
            "status": "blocked", "directory": str(directory), "chunk": chunk,
            "blocked_reason": "cannot seal the interrupted catalogue chunk; confirm the catalogue child has exited and replay the retained CatalogueResult.json using --repair-saved in a new directory",
            "recovery_log": str(log), "recovery_result": str(source), "recovery_error": str(error),
        }
    seal_chunk(directory, record, previous)
    return record


def repair_directory(directory, plan):
    if "saved_catalogue" not in plan:
        return directory / "CodexRepair"
    from InferenceGrid.BuilderDevelopment.Generation.GenerationPaths import CheckComponents
    shared = CheckComponents(directory.parent / "SavedCatalogueRepairs" / plan["saved_catalogue"]["sha256"])
    shared.mkdir(parents=True, mode=0o700, exist_ok=True)
    return shared


def repair_saved_chunk(root, directory, plan, record, *, seed=False):
    profile = plan.get("codex_repair")
    if not profile or not record or not record.get("catalogue_result_sha256"):
        return None
    from GapRepair.Run import process
    source = Path(plan["saved_catalogue"]["path"]) if seed else directory / record["catalogue_result"]
    store = source.parent / "Store" if seed else directory / "Catalogue" / "Store"
    output = repair_directory(directory, plan)
    try:
        result = process(
            root, source, record["catalogue_result_sha256"], profile, output,
            plan["source_revision"], lambda: requested_action(directory), store=store,
        )
    except InterruptedError:
        action = requested_action(directory)
        if action is None:
            raise
        state = {**record, "status": "stopped" if action == "stop" else "paused"}
    else:
        local = directory / "CodexRepair"
        if local != output:
            local.mkdir(mode=0o700, exist_ok=True)
            write_private(local / "Result.json", {**result, "evidence_directory": str(output)})
        if result["offline_finished"]:
            if seed:
                write_private(directory / "SavedCatalogueChecked.json", record)
            else:
                write_private(directory / RESULT, record)
            return None
        state = {**record, "status": "blocked", "repair_waiting": True,
                 "repair_report": str(directory / "CodexRepair" / "Result.json"),
                 "failure_report": result["failure_report"], "first_failure": result["first_failure"]}
    write_private(directory / RESULT, state)
    return state


def main(root, directory, seconds, arguments, resume, pause, stop, *, chunk_cases=60, native_defaults=False, repair=None, saved_catalogue=None, capture_priority=False, controller_root=None, repair_context=None, controller_admission=None):
    root = Path(root).resolve(strict=True)
    if not (pause or stop):
        from RuntimeMetadata import require_metadata
        require_metadata(root)
        if controller_root is not None:
            require_metadata(controller_root)
    directory = Path(directory).resolve()
    plan_path = directory / PLAN
    result_path = directory / RESULT
    request_path = directory / REQUEST
    if not (pause or stop) and not 1 <= seconds <= 3600:
        raise ValueError("chunk targets must leave time for native work to drain: expected 1-3600 seconds")
    if not 1 <= chunk_cases <= 60:
        raise ValueError("native catalogue chunk case limit must be between 1 and 60")
    if directory.is_relative_to(root):
        raise ValueError("use a new catalogue programme directory outside the source checkout")
    if not (resume or pause or stop):
        names = {value.partition("=")[0] for value in arguments}
        if not names & {"--catalogue", "--solidworks-catalogue"}:
            raise ValueError("catalogue programme requires a SOLIDWORKS catalogue")
        if names & {"--directory", "--max-seconds", "--batch-format", "--pause", "--resume", "--prepare-only"}:
            raise ValueError("catalogue run controls belong to the programme")
        directory.mkdir(mode=0o700)
    if not (pause or stop):
        descriptor = lock(directory / "ProgrammeCatalogue.lock")
    try:
        if not (resume or pause or stop):
            if native_defaults:
                from EncoderRoundTrip.ProgrammeNative import native_arguments
                arguments = native_arguments(directory, arguments)
            plan = {
                "schema": 1, "source_revision": revision(root), "source_root": str(root),
                "work_kind": "catalogue", "chunk_seconds": seconds, "chunk_cases": chunk_cases,
                "arguments": arguments,
                "invocation_directory": str(Path.cwd()),
            }
            if repair is not None:
                plan["codex_repair"] = repair
            if saved_catalogue is not None:
                from GapRepair.Host import pin_saved_catalogue
                plan["saved_catalogue"] = pin_saved_catalogue(saved_catalogue)
            write_private(plan_path, plan)
        plan_bytes = plan_path.read_bytes()
        plan = json.loads(plan_bytes)
        if not (pause or stop) and not 1 <= plan["chunk_seconds"] <= 3600:
            raise ValueError("saved chunk target leaves insufficient native drain time")
        plan_hash = sha256(plan_bytes)
        if plan.get("schema") != 1 or plan.get("source_root") != str(root):
            raise ValueError("catalogue programme requires its original pinned checkout")
        if resume and repair is not None:
            original = plan.get("codex_repair") or {}
            if (not original or any(original[key] != repair[key] for key in ("image", "guidance", "modules"))
                    or original.get("share_failure_evidence", False) != repair.get("share_failure_evidence", False)):
                raise ValueError("only the call limit may change when resuming an authorized repair programme")
            write_private(directory / "CodexRepairBudget.json", {"plan_sha256": plan_hash, "max_calls": repair["max_calls"]})
        budget_path = directory / "CodexRepairBudget.json"
        if plan.get("codex_repair") and budget_path.exists():
            budget = read(budget_path)
            if budget["plan_sha256"] != plan_hash:
                raise ValueError("repair budget belongs to a different plan")
            plan["codex_repair"]["max_calls"] = budget["max_calls"]
        if pause or stop:
            action = "stop" if stop else "pause"
            request(directory, action)
            catalogue = directory / "Catalogue"
            if catalogue.is_dir():
                write_private(catalogue / "CataloguePause.json", {"paused": True})
            return {
                "status": "stopping" if requested_action(directory) == "stop" else "pausing",
                "directory": str(directory),
            }
        if plan.get("source_revision") != revision(root):
            raise ValueError("catalogue programme requires its original pinned checkout")
        previous = latest_result(directory, plan_hash)
        if previous is not None and (previous.get("status") == "stopped" or
                                    previous.get("status") == "completed" and not capture_priority):
            return previous
        if requested_action(directory) == "stop":
            result = {**(previous or {}), "plan_sha256": plan_hash, "status": "stopped", "directory": str(directory)}
            write_private(result_path, result)
            return result
        if resume and (plan.get("codex_repair") or (directory/'ActiveControllerAdmission.json').is_file()):
            recovered = None
            newest_unsealed=any(path.name[14:-4].isdigit() and int(path.name[14:-4])>(previous.get('chunk',0) if previous else 0)
                                for path in directory.glob('CatalogueChunk*.log'))
            if newest_unsealed:
                recovered=recover_unsealed_chunk(directory,plan_hash,previous)
            elif capture_priority and not (previous or {}).get('supervisor_overlay_bootstrap_failed'):
                from EncoderRoundTrip.CaptureRecovery import recover_failed_capture
                recovered = recover_failed_capture(directory, plan_hash, previous)
            if recovered is None:
                recovered = recover_unsealed_chunk(directory, plan_hash, previous)
            if recovered is not None:
                if "catalogue_result_sha256" not in recovered:
                    return recovered
                previous = recovered
                if previous["status"] == "stopped" or previous["status"] == "completed" and not capture_priority:
                    return previous
        if controller_admission is not None:
            if not resume or not capture_priority or controller_root is None:
                raise ValueError("controller admission requires an explicit capture-priority resume")
            from EncoderRoundTrip.ControllerAdmission import admit
            admit(directory, root, controller_root, plan_hash, previous, *controller_admission)
        if capture_priority:
            from EncoderRoundTrip.ControllerAdmission import verify_committed
            verify_committed(directory, controller_root or root, plan_hash)
            active_admission = directory / "ActiveControllerAdmission.json"
            if active_admission.is_file():
                from EncoderRoundTrip.SupervisorRecovery import pending_recovery
                admitted = read(active_admission)
                if pending_recovery(directory, admitted):
                    previous = {**(previous or {}), "native_capture_pending": True,
                                "supervisor_recovery_admission": admitted["admission_sha256"]}
        request_path.unlink(missing_ok=True)
        if capture_priority:
            from EncoderRoundTrip.CapturePriority import continue_capture
            if repair_context and not plan.get("codex_repair"):
                raise ValueError("repair context requires an authorized repair profile")
            return continue_capture(root, directory, plan, plan_hash, previous, controller_root or root, repair_context)
        if plan.get("saved_catalogue"):
            seed_record = {"plan_sha256": plan_hash, "seed_waiting": True,
                           "catalogue_result_sha256": plan["saved_catalogue"]["sha256"]}
            checked = directory / "SavedCatalogueChecked.json"
            if checked.exists():
                if read(checked) != seed_record:
                    raise ValueError("prior catalogue repair belongs to a different plan")
            else:
                waiting = repair_saved_chunk(root, directory, plan, seed_record, seed=True)
                if waiting:
                    return waiting
            if previous and previous.get("seed_waiting"):
                previous = None
        if previous and plan.get("codex_repair"):
            waiting = repair_saved_chunk(root, directory, plan, previous)
            if waiting:
                return waiting
            if previous["status"] == "blocked":
                return previous
        catalogue = directory / "Catalogue"
        saved = any((catalogue / name).is_file() for name in ("CatalogueRun.json", "AuthoringRun.json"))
        if catalogue.exists() and not saved:
            raise ValueError("catalogue preparation was interrupted before its ledger was saved")
        cmd_args = ["--resume"] if saved else plan["arguments"]
        case_limit = plan.get("chunk_cases", 60) if "--author-samples" in plan["arguments"] else None
        chunk = 1 + max(
            (int(path.stem.removeprefix("CatalogueChunk").removesuffix("Cases"))
             for pattern in ("CatalogueChunk*.log", "CatalogueChunk*Cases.json")
             for path in directory.glob(pattern)),
            default=0,
        )
        while requested_action(directory) is None:
            if revision(root) != plan["source_revision"]:
                raise ValueError("catalogue programme checkout changed during execution")
            print(f"solidworks catalogue chunk {chunk} started", file=sys.stderr, flush=True)
            exit_code, elapsed, budget_reached = run_chunk(
                root, directory, plan["chunk_seconds"], cmd_args, chunk,
                plan["invocation_directory"], case_limit,
            )
            if plan.get("codex_repair"):
                exit_data = (json.dumps({
                    "schema": 1, "plan_sha256": plan_hash, "chunk": chunk, "exit_code": exit_code,
                    "elapsed_seconds": elapsed, "budget_reached": budget_reached,
                }, sort_keys=True) + "\n").encode()
                write_new(child_exit_path(directory, chunk), exit_data)
            record = chunk_report(directory, plan_hash, chunk, exit_code, elapsed, budget_reached)
            if plan.get("codex_repair"):
                record["child_exit_sha256"] = sha256(exit_data)
            seal_chunk(directory, record, previous)
            print(f"solidworks catalogue chunk {chunk} {record['status']}", file=sys.stderr, flush=True)
            if record["status"] in {"coverage_incomplete", "blocked"} and not requested_action(directory):
                waiting = repair_saved_chunk(root, directory, plan, record)
                if waiting:
                    return waiting
            if record["status"] != "coverage_incomplete":
                return record
            previous = record
            cmd_args = ["--resume"]
            chunk += 1
        action = requested_action(directory)
        result = {**(previous or {}), "plan_sha256": plan_hash, "status": "stopped" if action == "stop" else "paused", "directory": str(directory)}
        write_private(result_path, result)
        return result
    finally:
        if not (pause or stop):
            os.close(descriptor)
