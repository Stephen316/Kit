import json
import sys

from ApplicationWorkers.ApplicationProtocol import write_new
from EncoderRoundTrip.BackgroundRepairs import BackgroundRepairs
from EncoderRoundTrip.CaptureRecovery import native_capture_pending
from Sessions import write_private


def continue_capture(root, directory, plan, plan_hash, previous, controller_root, repair_context=None):
    from EncoderRoundTrip.CatalogueProgramme import (
        child_exit_path, chunk_report, read, requested_action, revision,
        run_chunk, seal_chunk, sha256,
    )

    binding = directory / "CapturePriorityController.json"
    if binding.exists() and repair_context is None:
        repair_context = read(binding).get("repair_context")
    controller = {
        "schema": 1, "plan_sha256": plan_hash,
        "controller_root": str(controller_root), "controller_revision": revision(controller_root),
        "native_root": str(root), "native_revision": plan["source_revision"],
        "repair_context": repair_context,
    }
    if binding.exists() and read(binding) != controller:
        raise ValueError("capture priority controller differs from its recorded revision")
    if not binding.exists():
        write_private(binding, controller)
    repairs = BackgroundRepairs(root, directory, plan, plan_hash, repair_context, tooling_root=controller_root,
                                controller_revision=controller["controller_revision"])
    record = previous
    native_finished = bool(previous and previous["status"] in {"completed", "blocked", "failed"}
                           and not previous.get("native_capture_pending"))
    try:
        if repairs.seed:
            repairs.submit({"catalogue_result_sha256": repairs.seed["sha256"]}, seed=True)
        if previous:
            repairs.submit(previous)
        for receipt in sorted(directory.glob("CatalogueChunk*Receipt.json")):
            repairs.submit(read(receipt))
        catalogue = directory / "Catalogue"
        saved = any((catalogue / name).is_file() for name in ("CatalogueRun.json", "AuthoringRun.json"))
        if catalogue.exists() and not saved:
            raise ValueError("catalogue preparation was interrupted before its ledger was saved")
        arguments = ["--resume"] if saved else plan["arguments"]
        case_limit = None
        chunk = 1 + max((int(path.name[14:-4]) for path in directory.glob("CatalogueChunk*.log")
                         if path.name[14:-4].isdigit()), default=0)
        while not native_finished and requested_action(directory) is None:
            if (revision(root) != plan["source_revision"] or
                    revision(controller_root) != controller["controller_revision"]):
                raise ValueError("capture or controller checkout changed during execution")
            repairs.status()
            print(f"solidworks catalogue chunk {chunk} started while repairs run independently", file=sys.stderr, flush=True)
            from EncoderRoundTrip.NativeWorkPolicy import observe
            with observe(directory, plan_hash, controller):
                exit_code, elapsed, budget_reached = run_chunk(
                    root, directory, plan["chunk_seconds"], arguments, chunk,
                    plan["invocation_directory"], case_limit,
                )
            exit_data = (json.dumps({
                "schema": 1, "plan_sha256": plan_hash, "chunk": chunk,
                "exit_code": exit_code, "elapsed_seconds": elapsed,
                "budget_reached": budget_reached,
            }, sort_keys=True) + "\n").encode()
            write_new(child_exit_path(directory, chunk), exit_data)
            record = chunk_report(directory, plan_hash, chunk, exit_code, elapsed, budget_reached, preserve_failed=True)
            if record["status"] == "failed" and record.get("catalogue_result"):
                record["native_capture_pending"] = native_capture_pending(directory, read(directory / record["catalogue_result"]))
                if previous and record["progress_sha256"] == previous.get("progress_sha256"):
                    record.update(native_capture_pending=False, quarantined_native_chunk=True,
                                  blocked_reason="exited native worker made no new job or attempt progress; unchanged work quarantined")
            record["child_exit_sha256"] = sha256(exit_data)
            from EncoderRoundTrip.SupervisorRecovery import annotate
            annotate(directory,record)
            reader_path = catalogue / "SolidworksReaderSession.json"
            if reader_path.is_file() and repairs.tooling:
                from InferenceInputs import read_file
                reader_data = read_file(reader_path, 1024 * 1024)
                reader_name = f"ReaderChunk{chunk:06}.json"
                write_new(directory / reader_name, reader_data)
                record.update(reader_report=reader_name, reader_report_sha256=sha256(reader_data))
            seal_chunk(directory, record, previous)
            print(f"solidworks catalogue chunk {chunk} {record['status']}", file=sys.stderr, flush=True)
            if not requested_action(directory):
                repairs.submit(record)
            if record["status"] != "coverage_incomplete" and not record.get("native_capture_pending"):
                native_finished = True
                break
            previous = record
            arguments = ["--resume"]
            chunk += 1
    finally:
        repair_status = repairs.close(interrupt=not native_finished or bool(requested_action(directory)))
    action = requested_action(directory)
    result = {**(record or {}), "plan_sha256": plan_hash, "directory": str(directory),
              "capture_priority": True, "repairs": repair_status}
    if action:
        result["status"] = "stopped" if action == "stop" else "paused"
    elif repair_status["repair_blocked"] and result.get("status") != "failed":
        result["status"] = "blocked"
        result["blocked_reason"] = "native work settled; independent repairs remain blocked"
    write_private(directory / "CapturePriorityResult.json", result)
    from EncoderRoundTrip.NativeWorkPolicy import publish
    try:
        publish(directory, plan_hash, controller, result)
    except Exception as error:
        write_private(directory / "NativeWorkPolicyError.json", {"error_class": type(error).__name__, "terminal_status": result.get("status")})
    return result
