import json

from ApplicationWorkers.ApplicationProtocol import write_new
from Sessions import read_bounded, write_private


def native_capture_pending(directory, report):
    pending = any(job.get("kind", "").startswith("capture.catalogue.solidworks") and
                  job.get("state") in {"queued", "running", "ready"}
                  for sample in report.get("samples", {}).values() for job in sample.get("jobs", []))
    if report.get("status") == "failed" and pending:
        return True
    failures = report.get("supervisor_failures")
    if report.get("status") != "failed" or not failures or any(
        failure != {"stage": "Authoring", "reason": "resident reader lifetime failed; inspect SolidworksReaderSession.json"}
        for failure in failures
    ):
        return False
    reader = read_bounded(directory / "Catalogue/SolidworksReaderSession.json")
    if (not {"returncode", "status", "memory_failure", "cancelled", "failures"} <= set(reader)
            or reader.get("returncode") != 0 or reader.get("status") != "ready"
            or reader.get("memory_failure") is not None or reader.get("cancelled") is not None
            or not reader.get("failures") or any(
                reason != "inference metadata exceeds its structural limit" for reason in reader["failures"]
            )):
        return False
    return any(
        job.get("kind") == "capture.catalogue.solidworks.batch" and job.get("state") == "queued"
        for sample in report.get("samples", {}).values() for job in sample.get("jobs", [])
    )


def recover_failed_capture(directory, plan_hash, previous):
    from EncoderRoundTrip.CatalogueProgramme import child_exit_path, child_report, read, sha256

    if not previous or previous.get("status") != "failed" or previous.get("catalogue_result_sha256"):
        return None
    chunk = previous["chunk"]
    receipt = directory / f"CatalogueChunk{chunk:06}Receipt.json"
    if read(receipt) != previous:
        raise ValueError("failed capture receipt differs from the saved programme result")
    exit_data = child_exit_path(directory, chunk).read_bytes()
    exited = json.loads(exit_data)
    if (sha256(exit_data) != previous.get("child_exit_sha256") or exited.get("exit_code") != 1
            or exited.get("plan_sha256") != plan_hash or exited.get("chunk") != chunk):
        raise ValueError("failed capture lacks a matching observed child exit")
    data, report = child_report(directory, chunk, 1, preserve_failed=True)
    if data is None or not native_capture_pending(directory, report):
        return None
    name = f"CatalogueChunk{chunk:06}.json"
    snapshot = directory / name
    if snapshot.exists():
        if snapshot.read_bytes() != data:
            raise ValueError("retained failed capture snapshot changed")
    else:
        write_new(snapshot, data)
    recovered = {**previous, "catalogue_result": name, "catalogue_result_sha256": sha256(data),
                 "catalogue_status": "failed", "native_capture_pending": True}
    recovery = {"schema": 1, "original_receipt_sha256": sha256(receipt.read_bytes()), "recovered": recovered}
    binding = directory / f"RecoveredCaptureChunk{chunk:06}Receipt.json"
    if binding.exists() and read(binding) != recovery:
        raise ValueError("failed capture recovery differs from its original binding")
    write_private(binding, recovery)
    return recovered
