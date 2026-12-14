from contextlib import nullcontext
from pathlib import Path
import secrets
import hashlib
import subprocess
import sys
import time
import tempfile
from threading import Lock

from EncoderRoundTrip.DesktopCrashRetry import heap_failure
from NativeAcceptance.Records import FileHash, ReadBytes, ReadJson, WriteJson


def worker_process(folder, pid, log, *, hold_stdin=False):
    from EncoderRoundTrip.DesktopProcess import DesktopProcess

    return DesktopProcess(
        [sys.executable, "-B", str(Path(__file__).with_name("DesktopWorker.py")), str(folder), str(pid)],
        Path.cwd(),
        stdout=log,
        hold_stdin=hold_stdin,
    )


EXIT_WAIT_SECONDS = (30, 30, 30)


class DesktopGroupFailure(RuntimeError):
    def __init__(self, folder, failure, kind):
        self.folder = folder
        self.failure = failure
        self.kind = kind
        super().__init__(f"native {kind}; inspect {folder.name}")


def rejection_kind(request, failure):
    operation = request["operation"]
    candidate = operation == "edit" or (operation == "measure" and request.get("role") == "candidate")
    if (
        (operation == "reopen" and failure.get("type") == "NativeDesktopReopenFailure")
        or (candidate and failure.get("type") == "NativeDesktopLoadFailure")
    ):
        planned = request.get("items", [request])
        matching = any(
            item["source"] == failure.get("source")
            and item["source_sha256"] == failure.get("source_sha256")
            and item.get("configuration") == failure.get("configuration")
            for item in planned
        )
        errors, warnings = failure.get("load_errors"), failure.get("load_warnings")
        if not matching or type(errors) is not int or type(warnings) is not int or not (errors or warnings):
            raise ValueError("native load rejection does not bind to its requested input and load flags")
        return "native_load_rejected"
    if (
        candidate and failure.get("type") == "DesktopEditSaveFailure"
        and failure.get("edit_save_failure") is True
        and failure.get("retryable") is False
    ):
        errors = failure["save_status"]["errors"]
        warnings = failure["save_status"]["warnings"]
        destination = failure["destination"]
        planned = request.get("items")
        prefixes = [f"{Path(item['source']).stem}-edit-" for item in planned] if planned else ["edit-"]
        if not isinstance(destination, str) or not any(
            destination.startswith(prefix) and destination.endswith(".SLDPRT")
            and destination[len(prefix):-len(".SLDPRT")].isdigit()
            for prefix in prefixes
        ):
            raise ValueError("native save rejection does not bind to its requested edit")
        if type(errors) is int and type(warnings) is int and (errors or warnings):
            return "native_save_rejected"
    return None


def stop_owned(cad, folder, life, capacity=None, *, representative=False, on_unconfirmed=None):
    started = time.monotonic()
    life.update(exit_observed=False, exit_wait_timeouts=0, exit_wait_budget_seconds=sum(EXIT_WAIT_SECONDS))
    receipt = folder / "Lifetime.json"
    extended_wait = False
    try:
        try:
            if cad.poll() is None and cad.kill():
                life["forced_stop"] = True
        except Exception as error:
            life["termination_error"] = f"{type(error).__name__}: {error}"
        for timeout in EXIT_WAIT_SECONDS:
            try:
                status = cad.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                life["exit_wait_timeouts"] += 1
                if capacity is not None and not extended_wait:
                    capacity.defer_for_exit(cad)
                    extended_wait = True
            except Exception as error:
                life["exit_wait_error"] = f"{type(error).__name__}: {error}"
                break
            else:
                if status is not None:
                    life.update(
                        exit_code=status,
                        ended=time.time(),
                        exit_observed=True,
                        exit_wait_seconds=time.monotonic() - started,
                    )
                    WriteJson(receipt, life)
                    return
                life["exit_wait_error"] = "owned process wait returned no exit code"
                break

        error = RuntimeError(f"owned process exit could not be confirmed; inspect {receipt}")
        life.update(
            exit_unconfirmed_at=time.time(),
            exit_wait_seconds=time.monotonic() - started,
            exit_observation_error=str(error),
        )
        if on_unconfirmed is not None:
            on_unconfirmed(error)
        elif capacity is not None:
            capacity.block_launches(error)
        WriteJson(receipt, life)
        raise error
    finally:
        try:
            if capacity is not None:
                if extended_wait:
                    capacity.resume_after_exit_wait(cad)
                capacity.untrack(cad, representative=representative and life["exit_observed"])
        finally:
            cad.close()


def executable():
    import winreg

    clsid = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, r"SldWorks.Application\CLSID")
    path = Path(
        winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, "CLSID\\" + clsid + r"\LocalServer32").strip('"')
    ).resolve(strict=True)
    if path.name.lower() != "sldworks.exe":
        raise ValueError("unexpected registered executable")
    return path


class DesktopSession:
    def __init__(self, directory, attempts, launch_offset=0.0, keep_ready=False, capacity=None, *, attempt_ledger=None):
        self.directory = directory
        self.attempts = attempts
        self.exe = executable()
        self.launch_offset = launch_offset
        self.launch_lock = Lock()
        self.next_launch = 0.0
        self.launch_failure = None
        self.keep_ready = keep_ready
        self.resident_lock = Lock()
        self.resident = None
        self.resident_attempt = 0
        self.desktop_save_campaign = secrets.token_hex(24)
        self.capacity = capacity
        self.attempt_ledger = attempt_ledger

    def stop_resident(self):
        if self.resident is None:
            return
        cad, folder, life, worker = self.resident
        self.resident = None
        try:
            if worker is not None:
                try:
                    worker.stdin.close()
                    try:
                        worker.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        worker.kill()
                        worker.wait(timeout=15)
                    life["worker_exit_code"] = worker.returncode
                finally:
                    self.close_worker(worker)
        finally:
            stop_owned(
                cad, folder, life, self.capacity, representative="ready" in life, on_unconfirmed=self.block_launches
            )

    def ensure_ready(self):
        if not self.keep_ready:
            return
        with self.resident_lock:
            if (
                self.resident is not None
                and self.resident[0].poll() is None
                and self.resident[3].poll() is None
            ):
                return
            self.stop_resident()
            while self.resident_attempt < self.attempts:
                self.resident_attempt += 1
                folder = Path(tempfile.mkdtemp(prefix="standby-", dir=self.directory))
                nonce = secrets.token_hex(24)
                WriteJson(folder / "Request.json", {"operation": "standby", "nonce": nonce})
                admission = (
                    self.capacity.admit(self.try_launch, operation="standby", file_count=0)
                    if self.capacity is not None else nullcontext()
                )
                with admission as launched:
                    started, cad = self.launch() if launched is None else launched
                    self.track(cad, "standby")
                life = {
                    "pid": cad.pid,
                    "started": started,
                    "operation": "standby",
                    "attempt": self.resident_attempt,
                }
                self.resident = cad, folder, life, None
                ready = False
                try:
                    with (folder / "Worker.log").open("xb") as log:
                        worker = worker_process(folder, cad.pid, log, hold_stdin=True)
                    self.resident = cad, folder, life, worker
                    self.track(worker, "standby_worker")
                    deadline = time.monotonic() + 70
                    marker = folder / "Ready.json"
                    while worker.poll() is None and cad.poll() is None and time.monotonic() < deadline:
                        self.observe_attachment(cad, folder, nonce, life)
                        if marker.exists():
                            record = ReadJson(marker)
                            if record != {"pid": cad.pid, "nonce": nonce, "documents": 0}:
                                raise ValueError("standby ownership or initial document count differs")
                            if not self.observe_attachment(cad, folder, nonce, life):
                                raise ValueError("standby readiness lacks the native attachment receipt")
                            life["ready"] = time.time()
                            ready = True
                            return
                        time.sleep(0.1)
                    failure = ReadJson(folder / "Failure.json") if (folder / "Failure.json").exists() else {}
                    life.update(worker_failure=failure, timed_out=time.monotonic() >= deadline)
                    if failure.get("registration_timeout") and self.capacity is not None:
                        life["native_retry_backoff"] = self.capacity.native_retry_backoff(
                            "registration_timeout", self.resident_attempt - 1
                        )
                    if cad.poll() is None and not life["timed_out"] and not failure.get("retryable"):
                        raise RuntimeError(f"standby could not establish ownership; inspect {folder}")
                finally:
                    if not ready:
                        self.stop_resident()
            raise RuntimeError("standby instance exhausted its startup or replacement attempts")

    def __enter__(self):
        self.ensure_ready()
        return self

    def __exit__(self, *_):
        self.stop_resident()

    def block_launches(self, error):
        with self.launch_lock:
            if self.launch_failure is None:
                self.launch_failure = error
        if self.capacity is not None:
            self.capacity.block_launches(error)

    def try_launch(self):
        from EncoderRoundTrip.DesktopDiskFloor import check_disk_floor
        check_disk_floor()
        from EncoderRoundTrip.DesktopProcess import DesktopProcess

        with self.launch_lock:
            if self.launch_failure is not None:
                raise RuntimeError("native launches blocked after unconfirmed owned process exit") from self.launch_failure
            delay = self.next_launch - time.monotonic()
            if delay > 0:
                return None, delay
            self.next_launch = time.monotonic() + self.launch_offset
            started = time.time()
            return (started, DesktopProcess([str(self.exe)], self.exe.parent, allow_descendants=True)), 0

    def launch(self):
        while True:
            result, delay = self.try_launch()
            if result is not None:
                return result
            time.sleep(delay)

    def track(self, process, kind):
        if self.capacity is not None:
            self.capacity.track(process, kind)

    def observe_attachment(self, process, folder, nonce, record):
        if "attached" in record:
            return True
        marker = folder / "Attached.json"
        if not marker.exists():
            return False
        if ReadJson(marker) != {"pid": process.pid, "nonce": nonce}:
            raise ValueError("native attachment receipt identity differs")
        if self.capacity is not None:
            self.capacity.attached(process)
        record["attached"] = time.time()
        return True

    def close_worker(self, worker):
        try:
            if self.capacity is not None:
                self.capacity.untrack(worker)
        finally:
            worker.close()

    def run(self, request, payload=None, inputs=()):
        ledger = self.attempt_ledger if request["operation"] in ("edit", "reopen", "measure") else None
        for retry in range(self.attempts):
            self.ensure_ready()
            folder, token = self.stage(request, payload, inputs)
            operation = "control" if request["operation"] == "measure" and request.get("role") == "control" else request["operation"]
            file_count = len(request["items"]) if "items" in request else 1
            admission = (
                self.capacity.admit(self.try_launch, operation=operation, file_count=file_count)
                if self.capacity is not None else nullcontext()
            )
            intent = ledger.begin(request, folder, token, retry + 1) if ledger is not None else None
            try:
                with admission as launched:
                    _, result, delay = self.attempt(request, payload, inputs, retry, folder, token, launched)
            except DesktopGroupFailure as error:
                if ledger is not None:
                    ledger.finish(intent, "rejected", failure=error.failure)
                raise
            if ledger is not None:
                ledger.finish(intent, "success" if result is not None else "retryable", result=result)
            if result is not None:
                return folder, result
            if delay and self.capacity is None and retry + 1 < self.attempts:
                time.sleep(delay)
        if request["operation"] in ("edit", "reopen") or (
            request["operation"] == "measure" and request.get("role") == "candidate"
        ):
            lifetime = ReadJson(folder / "Lifetime.json")
            if lifetime.get("exit_observed") is True:
                details = {
                    key: lifetime[key] for key in
                    ("worker_failure", "unexpected_native_exit", "native_exit_code", "worker_exit_code", "timed_out")
                }
                raise DesktopGroupFailure(folder, details, "retry_exhausted")
        raise RuntimeError(f"native infrastructure retry limit reached at {folder}")

    def stage(self, request, payload, inputs):
        folder = Path(tempfile.mkdtemp(prefix="session-", dir=self.directory))
        token = secrets.token_hex(24)
        if payload is not None:
            (folder / "source.SLDPRT").write_bytes(payload)
        for item, content in zip(request.get("items", []) if inputs else [], inputs, strict=True):
            data = ReadBytes(content) if isinstance(content, Path) else content
            if hashlib.sha256(data).hexdigest() != item["source_sha256"]:
                raise ValueError("native input changed before staging")
            (folder / item["source"]).write_bytes(data)
        staged_request = {**request, "nonce": token}
        if request["operation"] in ("author", "edit") or (
            request["operation"] == "measure" and request.get("role") == "candidate"
        ):
            staged_request["desktop_save_campaign"] = self.desktop_save_campaign
        WriteJson(folder / "Request.json", staged_request)
        return folder, token

    def attempt(self, request, payload, inputs, retry, folder, token, launched):
        start, cad = self.launch() if launched is None else launched
        self.track(cad, "work")
        worker = None
        retry_delay = 0
        representative = False
        rejected = None
        incomplete = False
        record = {
            "pid": cad.pid,
            "started": start,
            "attempt": retry + 1,
            "operation": request["operation"],
        }
        try:
            with (folder / "Worker.log").open("xb") as log:
                worker = worker_process(folder, cad.pid, log)
                self.track(worker, "worker")
                limit = time.monotonic() + 180 + 15 * len(request.get("items", []))
                while worker.poll() is None and cad.poll() is None and time.monotonic() < limit:
                    self.observe_attachment(cad, folder, token, record)
                    time.sleep(0.1)
                native_exited = cad.poll() is not None
                worker_code = worker.poll()
                worker_crashed = worker_code is not None and (worker_code & 0xC0000000) == 0xC0000000
                failure = ReadJson(folder / "Failure.json") if (folder / "Failure.json").exists() else {}
                rejected = rejection_kind(request, failure)
                author_failure = request["operation"] == "author" and failure.get("author_infrastructure") is True
                reopen_failure = request["operation"] == "reopen" and failure.get("clean_reopen_failure") is True
                retryable = rejected is None and (
                    (
                        failure.get("retryable", False)
                        and not failure.get("author_infrastructure")
                        and not failure.get("clean_reopen_failure")
                    )
                    or author_failure
                    or reopen_failure
                    or failure.get("sharing_violation", False)
                    or (not failure and (native_exited or worker_crashed or time.monotonic() >= limit))
                )
                if retryable:
                    if failure.get("sharing_violation"):
                        retry_delay = (
                            self.capacity.sharing_violation(retry)
                            if self.capacity is not None
                            else min(8, 2 ** (retry + 1))
                        )
                        record["sharing_retry_delay_seconds"] = retry_delay
                    elif author_failure:
                        retry_delay = self.capacity.author_failure(retry) if self.capacity is not None else min(8, 3 * (retry + 1))
                        record["author_retry_delay_seconds"] = retry_delay
                    elif reopen_failure or failure.get("registration_timeout"):
                        reason = "clean_reopen_failure" if reopen_failure else "registration_timeout"
                        backoff = (
                            self.capacity.native_retry_backoff(reason, retry)
                            if self.capacity is not None
                            else {"delay_seconds": min(8, 3 * (retry + 1))}
                        )
                        retry_delay = backoff["delay_seconds"]
                        record["native_retry_backoff"] = {"reason": reason, **backoff}
                    record.update(
                        unexpected_native_exit=native_exited,
                        native_exit_code=cad.returncode,
                        worker_exit_code=worker_code,
                        worker_failure=failure,
                        timed_out=time.monotonic() >= limit,
                    )
                elif rejected is not None:
                    if worker_code in (None, 0) or not self.observe_attachment(cad, folder, token, record):
                        raise ValueError("native group rejection lacks an owned worker failure")
                    record.update(worker_exit_code=worker_code, worker_failure=failure)
                elif worker_code != 0 or failure:
                    incomplete = True
                    record.update(worker_exit_code=worker_code, worker_failure=failure, timed_out=time.monotonic() >= limit)
                else:
                    if not self.observe_attachment(cad, folder, token, record):
                        raise ValueError("native measurement lacks the attachment receipt")
                    result = ReadJson(folder / "Worker.json")
                    if result["nonce"] != token or result["pid"] != cad.pid:
                        raise ValueError("worker response identity mismatch")
                    representative = True
        finally:
            try:
                if worker is not None:
                    try:
                        if worker.poll() is None:
                            worker.kill()
                            worker.wait(timeout=15)
                    finally:
                        self.close_worker(worker)
            finally:
                stop_owned(
                    cad, folder, record, self.capacity, representative=representative,
                    on_unconfirmed=self.block_launches,
                )
        if incomplete and heap_failure(record, failure, rejected):
            retryable = True
            reason = "owned_native_heap_failure"
            backoff = (
                self.capacity.native_retry_backoff(reason, retry)
                if self.capacity is not None
                else {"delay_seconds": min(8, 3 * (retry + 1))}
            )
            retry_delay = backoff["delay_seconds"]
            record.update(unexpected_native_exit=True, native_exit_code=record["exit_code"],
                          native_retry_backoff={"reason": reason, **backoff})
            WriteJson(folder / "Lifetime.json", record)
        elif incomplete:
            raise RuntimeError(f"owned session incomplete; inspect {folder}")
        if retryable:
            return folder, None, retry_delay
        if not record.get("exit_observed") or (rejected is None and not record.get("forced_stop")):
            raise ValueError("did not observe the owned batch termination")
        if payload is not None and FileHash(folder / "source.SLDPRT") != request["source_sha256"]:
            raise ValueError("native measurement changed its source")
        for item in request["items"] if inputs else ():
            if FileHash(folder / item["source"]) != item["source_sha256"]:
                raise ValueError("native group changed its input")
        if rejected is not None:
            raise DesktopGroupFailure(folder, failure, rejected)
        if payload is not None:
            result["source_sha256"] = request["source_sha256"]
        return (
            folder,
            {
                **result,
                "process_lifetime": record,
                "documents_after": 0,
                "document_count_basis": "owned_process_terminated",
            },
            0,
        )

    def measure(self, application, availability, payload, suffix, role, configuration=None):
        import hashlib

        if application != "solidworks" or suffix != ".SLDPRT":
            raise ValueError("unsupported desktop measurement")
        yield self.run(
            {
                "operation": "measure",
                "source": "source.SLDPRT",
                "source_sha256": hashlib.sha256(payload).hexdigest(),
                "role": role,
                "configuration": configuration,
            },
            payload,
        )
