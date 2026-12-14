from contextlib import nullcontext
import json
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(root / name) for name in ("re/automation", "re", "src")]

from ApplicationWorkers.ApplicationProtocol import write_new
from EncoderRoundTrip.Artifacts import NATIVE_LIMIT, RECORD_LIMIT, digest, read_record
from EncoderRoundTrip.Pipeline import ROLES
from EncoderRoundTrip.Receipts import validate_attachment_pair
from NativeAcceptance.Records import ReadBytes, WriteJson


class ReceiptReplayError(ValueError):
    pass


def receipt_record(trial, *, checkout=None):
    try:
        manifest = trial / "Writer" / "manifest.json"
        if checkout is not None:
            original = ReadBytes(manifest, RECORD_LIMIT)
            declared = read_record(original)
            if any(declared.get(key) != value for key, value in checkout.items()):
                raise ValueError("receipt manifest differs from the campaign SDK epoch")
        measurements = {role: trial / (role + "-measurement.json") for role in ROLES}
        validated = validate_attachment_pair(trial / "Writer", measurements)
        if checkout is not None and ReadBytes(manifest, RECORD_LIMIT) != original:
            raise ValueError("receipt manifest changed during independent replay")
    except Exception as error:
        role = getattr(error, "role", None)
        messages = []
        while error is not None:
            messages.append({"type": type(error).__name__, "message": str(error)[:2048]})
            error = error.__cause__
        return {"status": "failed", "role": role, "errors": messages}
    return {
        "status": "passed",
        "attachments": {role: value[2] for role, value in validated.items()},
        **({"manifest_sha256": digest(original)} if checkout is not None else {}),
    }


def replay(trial):
    record = receipt_record(trial)
    print(json.dumps(record, allow_nan=False))
    return int(record["status"] != "passed")


def _isolated_record(trial, offline_pool):
    record = None if offline_pool is None else offline_pool.replay(trial)
    if record is not None:
        return {**record, "worker_mode": "campaign_worker", "worker_exit": None}
    child = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve()), str(trial)],
        capture_output=True,
        timeout=120,
    )
    return {**json.loads(child.stdout), "worker_exit": child.returncode}


def attach_desktop_receipts(trial, *, offline_pool=None):
    try:
        record = _isolated_record(trial, offline_pool)
        if record.get("status") not in {"passed", "failed"} or "worker_exit" not in record:
            raise ValueError("isolated receipt worker returned an invalid result")
    except (OSError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        WriteJson(trial / "ReceiptReplay.json", {"status": "failed", "type": type(error).__name__, "error": str(error)})
        raise ReceiptReplayError("isolated receipt validation did not return a result") from error
    WriteJson(trial / "ReceiptReplay.json", record)
    if record["worker_exit"] or record.get("status") != "passed":
        details = record.get("errors", [{}])[-1]
        raise ReceiptReplayError(details.get("message", "isolated receipt validation failed"))

    try:
        attachments = record["attachments"]
        publication = []
        for role in ROLES:
            evidence = attachments[role]
            content = ReadBytes(trial / (role + "-measurement.json"), RECORD_LIMIT)
            receipt = evidence["receipt"]
            if receipt != {"path": role + "-receipt.json", "sha256": digest(content), "bytes": len(content)}:
                raise ValueError(f"{role} measurement changed after isolated receipt validation")
            publication.append((trial / "Writer" / receipt["path"], content))

        guard = nullcontext() if offline_pool is None else offline_pool.publication_guard()
        with guard:
            if "manifest_sha256" in record and digest(
                ReadBytes(trial / "Writer" / "manifest.json", RECORD_LIMIT)
            ) != record["manifest_sha256"]:
                raise ValueError("receipt manifest changed after isolated receipt validation")
            for role in ROLES:
                candidate = trial / "Writer" / (role + ".SLDPRT")
                if digest(ReadBytes(candidate, NATIVE_LIMIT)) != attachments[role]["candidate_sha256"]:
                    raise ValueError(f"{role} candidate changed after isolated receipt validation")
            created = []
            try:
                for path, content in publication:
                    write_new(path, content)
                    created.append(path)
                for role in ROLES:
                    path = trial / (role + "-attachment.json")
                    WriteJson(path, attachments[role])
                    created.append(path)
            except Exception:
                for path in reversed(created):
                    path.unlink()
                raise
    except (KeyError, OSError, TypeError, ValueError, RuntimeError) as error:
        WriteJson(trial / "ReceiptReplay.json", {"status": "failed", "type": type(error).__name__, "error": str(error)})
        raise ReceiptReplayError("isolated receipt publication failed") from error


if __name__ == "__main__":
    sys.exit(replay(Path(sys.argv[1])))
