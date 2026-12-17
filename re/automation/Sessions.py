import json
import math
import os
import secrets
import shutil
import signal
import sys
import time
from pathlib import Path

from CaptureTools.Catalogue.SolidWorks.SolidRecovery import ORACLE_BUSY, ORACLE_BUSY_REASON, RPC_LOST, SHUTDOWN_TIMEOUT
from CaptureTools.Catalogue.SolidWorks.SolidRecovery import (
    CAPTURE_CONTRACT_FAILURE, RPC_LOST, SHUTDOWN_TIMEOUT, UNSAFE_NATIVE_EXIT,
)
from LogCapture import LogCapture
from LinuxOomProof import verified_oom
from OutputManifest import InvalidOutput
from Processes import KILL_SIGNAL, finish_process, process_start, signal_group, start_process, stderr_tail
from Records import canonical
from Runners import result_error, safe_name

ENVIRONMENT = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ")


def write_private(path, value):
    path = Path(path)
    staged = path.with_name(f".{path.name}.{secrets.token_hex(8)}")
    descriptor = os.open(staged, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        output.write(canonical(value) + "\n")
        output.flush()
        os.fsync(output.fileno())
    os.replace(staged, path)


def read_bounded(path, limit=1024 * 1024):
    with Path(path).open("rb") as source:
        content = source.read(limit + 1)
    if len(content) > limit:
        raise ValueError("file exceeds 1 MiB")
    return json.loads(content.decode("utf-8"))


class Session:
    def __init__(self, supervisor, pool, claim, claim_path, name):
        self.supervisor = supervisor
        self.pool = pool
        self.claim = claim
        self.claim_path = claim_path
        self.name = name
        self.spec = claim["job"]
        self.directory = supervisor.sessions / name
        self.process = None
        self.pid = None
        self.started = time.time()
        self.deadline = claim["deadline"]
        self.stop_at = self.deadline - min(supervisor.grace + 2, self.spec["timeout_seconds"] / 2)
        self.renew_every = self.spec["lease_seconds"] / 3
        self.next_renew = self.started + self.renew_every
        self.stop_reason = None
        self.kill_at = None
        self.killed = False
        self.logs = {}
        self.memory_peak = 0
        self.memory_limit = supervisor.registry.runners[self.spec["kind"]]["max_memory_mib"] * 1048576
        self.oom_window = None

    def prepare(self):
        self.directory.mkdir(mode=0o700)
        (self.directory / "inputs").mkdir(mode=0o700)
        (self.directory / "work").mkdir(mode=0o700)
        inputs = {}
        for role, item in self.claim["snapshot"]["inputs"].items():
            owner=getattr(self,'preparation_owner',self)
            if owner.stop_reason is not None or not self.supervisor.admission_allowed(owner.pool) or time.time() >= owner.stop_at:
                raise OSError('input preparation cancelled before fetch')
            digest = safe_name(item["sha256"])
            target = self.directory / "inputs" / digest
            if not target.exists():
                if hasattr(self, "preparation_heartbeat"):
                    self.preparation_heartbeat()
                if owner.stop_reason is not None or not self.supervisor.admission_allowed(owner.pool) or time.time() >= owner.stop_at:
                    raise OSError('input preparation cancelled after lease service before fetch')
                from LeaseServicing import service_call
                service_call(self.supervisor,self.supervisor.adapter.FetchInput,digest,target,
                             preparing=(owner,))
                if owner.stop_reason is not None or not self.supervisor.admission_allowed(owner.pool) or time.time() >= owner.stop_at:
                    raise OSError('input preparation cancelled after fetch')
            inputs[role] = {"binding": item["binding"], "sha256": digest, "path": f"inputs/{digest}"}
        write_private(self.directory / "job.json", {
            "session_version": 1, "session": self.name, "pool": self.pool, "job": self.spec,
            "generation": self.claim["generation"], "attempt": self.claim["attempt"],
            "fingerprint": self.claim["fingerprint"], "inputs": inputs,
            "dependencies": self.claim["snapshot"].get("dependencies", {}),
            **({"failure_store": str(self.supervisor.adapter.store)} if self.spec["kind"] == "catalogue.decode" and hasattr(self.supervisor.adapter, "store") and self.supervisor.adapter.store == self.directory.parents[2] / "Store" else {}),
            "stop_at": self.stop_at, "result": "result.json", "work": "work",
        })

    def start(self):
        if self.stop_reason is not None or not self.supervisor.admission_allowed(self.pool) or time.time() >= self.stop_at:
            raise OSError('runner admission cancelled before held process creation')
        argv = self.supervisor.registry.argv(self.spec["kind"], self.directory)
        work = str(self.directory / "work")
        environment = {name: os.environ[name] for name in ENVIRONMENT if name in os.environ}
        environment.update({"HOME": work, "TMPDIR": work, "KIT_SESSION": str(self.directory)})
        if sys.platform == "win32":
            environment.update({name: os.environ[name] for name in ("SystemRoot", "WINDIR", "PATHEXT") if name in os.environ})
            environment.update({"USERPROFILE": work, "TEMP": work, "TMP": work})
        release = None
        try:
            for name in ("stdout", "stderr"):
                self.logs[name] = LogCapture(self.directory / f"{name}.log", self.supervisor.max_log_bytes)
            self.process, release = start_process(argv, self.supervisor.root, environment, self.logs["stdout"].writer, self.logs["stderr"].writer)
            self.pid = self.process.pid
            self.process_start = self.process.identity if os.name == "nt" else process_start(self.pid)
            if self.process_start is None:
                raise OSError("process identity unavailable before runner release")
            observer = self.supervisor.linux_oom_observer
            if release is not None and observer is not None and not hasattr(self, "members"):
                self.oom_window = observer.arm(self.name, self.pid, self.process_start)
                if self.oom_window is None:
                    raise OSError("kernel OOM observer did not arm the held worker")
            write_private(self.directory / "session.json", {
                "session_version": 1, "session": self.name, "pool": self.pool, "job_id": self.spec["id"],
                "attempt": self.claim["attempt"], "pid": self.pid, "process_start": self.process_start,
                "claim_file": str(self.claim_path), "started_at": self.started,
                "job_object": getattr(self.process, "job_name", None),
                **({"group_session_version": 1, "group_size": len(self.members), "jobs": [member.spec["id"] for member in self.members]} if hasattr(self, "members") else {}),
            })
            if release is not None:
                metadata = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                try:
                    os.fsync(metadata)
                finally:
                    os.close(metadata)
            if self.stop_reason is not None or not self.supervisor.admission_allowed(self.pool) or time.time() >= self.stop_at:
                raise OSError('runner admission cancelled before held process release')
            from LeaseServicing import service_call
            lease = service_call(self.supervisor,
                self.supervisor.adapter.RenewGroup if hasattr(self,'members') else self.supervisor.adapter.RenewLease,
                self.claim_path,preparing=(self,),renewing=(self,))
            now = time.time()
            members = lease.get("members") if hasattr(self, "members") and isinstance(lease, dict) else [lease]
            expected = len(self.members) if hasattr(self, "members") else 1
            if not isinstance(lease, dict) or type(lease.get("stale")) is not bool or lease["stale"] or not isinstance(members, list) or len(members) != expected:
                raise OSError("invalid or stale lease response before runner release")
            if any(not isinstance(item, dict) or type(item.get("stale")) is not bool or item["stale"] or any(type(item.get(key)) not in (int, float) or not math.isfinite(item[key]) or item[key] <= now for key in ("deadline", "lease_until")) for item in members) or now >= self.stop_at:
                raise OSError("lease or execution deadline expired before runner release")
            self.next_renew = now + self.renew_every
            if self.stop_reason is not None or not self.supervisor.admission_allowed(self.pool) or time.time() >= self.stop_at:
                raise OSError('runner admission cancelled after held renewal before release')
            if release is not None:
                if os.write(release, b"x") != 1:
                    raise OSError("runner launch gate did not receive its release byte")
            else:
                self.process.resume()
        except BaseException:
            try:
                if release is not None:
                    os.close(release)
                    release = None
                if self.process is not None:
                    signal_group(self.process.pid, KILL_SIGNAL)
                    self.process.wait()
            finally:
                self.close_oom_window()
            raise
        finally:
            if release is not None:
                os.close(release)
            for capture in self.logs.values():
                if self.process is None:
                    capture.close()
                else:
                    capture.close_writer()

    def begin_stop(self, reason, now):
        if self.stop_reason is not None:
            return
        self.stop_reason = reason
        if self.pid is None:
            return
        signal_group(self.pid, signal.SIGTERM)
        self.kill_at = now + max(0.1, min(self.supervisor.grace, self.deadline - now - 1))

    def tend(self, now, paused):
        for capture in self.logs.values():
            capture.drain()
        memory = self.supervisor.budget.groups.get(self.pid)
        if memory is not None:
            self.memory_peak = max(self.memory_peak, memory)
        finished = finish_process(self.process)
        if finished is not None:
            return self.complete(finished)
        if self.stop_reason is not None:
            if not self.killed and now >= self.kill_at:
                signal_group(self.pid, KILL_SIGNAL)
                self.killed = True
            return None
        if memory is None:
            self.begin_stop("resource_measurement_unavailable", now)
            return None
        if memory > self.memory_limit:
            self.begin_stop("memory_limit", now)
            return None
        if now >= self.next_renew:
            self.renew(now)
            if self.stop_reason is not None:
                return None
        if now >= self.stop_at:
            self.begin_stop("deadline", now)
        elif self.pool in paused:
            self.begin_stop("pool_paused", now)
        return None

    def renew(self, now):
        renewal_started = time.monotonic()
        self.supervisor.report("lease_renewal_started", self, {
            "scheduled_at": self.next_renew,
            "lateness_seconds": max(0, time.time() - self.next_renew),
            "supervisor_now": now,
        })
        try:
            if hasattr(self, "members"):
                from LeaseServicing import service_call
                lease = service_call(self.supervisor,self.supervisor.adapter.RenewGroup,self.claim_path,
                                     preparing=() if self.pid is not None else (self,),renewing=(self,))
                members = lease.get("members") if isinstance(lease, dict) else None
                if not isinstance(members, list) or len(members) != len(self.members) or any(not isinstance(item, dict) or type(item.get("stale")) is not bool for item in members) or type(lease.get("stale")) is not bool or lease["stale"] != any(item["stale"] for item in members):
                    raise ValueError("group renewal response does not match member lease contract")
            else:
                from LeaseServicing import service_call
                lease = service_call(self.supervisor,self.supervisor.adapter.RenewLease,self.claim_path,
                                     preparing=() if self.pid is not None else (self,),renewing=(self,))
        except Exception as error:
            self.supervisor.report("renew_error", self, {"error": f"{type(error).__name__}: {error}"[:2048], "duration_seconds": time.monotonic() - renewal_started})
            self.next_renew = now + min(1, self.renew_every)
        else:
            self.supervisor.report("lease_renewal_finished", self, {
                "duration_seconds": time.monotonic() - renewal_started,
                "stale": lease["stale"],
                "lease_until": lease.get("lease_until"),
            })
            if lease["stale"]:
                self.begin_stop("stale_lease", now)
            self.next_renew = now + self.renew_every

    def exit_receipt(self, exit_info):
        for capture in self.logs.values():
            capture.close()
        ended = time.time()
        receipt = {
            "receipt_version": 1, "session": self.name, "pool": self.pool, "job_id": self.spec["id"],
            "kind": self.spec["kind"], "attempt": self.claim["attempt"], "pid": self.pid,
            "process_start": self.process_start, "exit_status": exit_info["exit_status"],
            "signal": exit_info["signal"], "stop_reason": self.stop_reason,
            "started_at": self.started, "ended_at": ended, "duration_seconds": ended - self.started,
            "peak_memory_bytes": exit_info["peak_memory_bytes"], "orphan": False,
            "logs": {name: capture.receipt() for name, capture in self.logs.items()},
            "sampled_group_peak_memory_bytes": self.memory_peak,
            "memory_limit_bytes": self.memory_limit,
        }
        oom = self.close_oom_window(receipt)
        if oom is not None:
            receipt["kernel_oom"] = oom
        write_private(self.directory / "receipt.json", receipt)
        return receipt

    def close_oom_window(self, receipt=None):
        window, self.oom_window = self.oom_window, None
        if window is None:
            return None
        try:
            try:
                observation = window.finish(receipt) if receipt is not None else None
            finally:
                window.close()
            return verified_oom(observation, receipt) if receipt is not None else None
        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as error:
            self.supervisor.report(
                "kernel_oom_observation_failed", self,
                {"error": f"{type(error).__name__}: {error}"[:2048]},
            )
            return None

    def result_payload(self, receipt, stderr_path=None):
        result, error, tail = None, None, None
        if self.stop_reason is not None:
            outcome, reason = "retry", f"session stopped: {self.stop_reason}"
        elif receipt["signal"] is not None:
            outcome, reason = "retry", f"runner ended by signal {receipt['signal']}"
        elif receipt["exit_status"] != 0:
            tail = stderr_tail(self.directory / "stderr.log" if stderr_path is None else stderr_path)
            status = receipt["exit_status"]
            outcome, reason = "retry", f"runner exited with status {status}"
            if self.spec["kind"] in ("capture.catalogue.solidworks", "capture.catalogue.solidworks.batch"):
                if status == ORACLE_BUSY and len(self.spec["resources"]) == 1:
                    outcome, reason = "waiting_application", ORACLE_BUSY_REASON
                elif status == RPC_LOST:
                    reason = "SOLIDWORKS COM/RPC session lost; retry in a fresh owned process"
                    counter = getattr(self.supervisor.adapter, "CountRpcLoss", None)
                    if not callable(counter):
                        outcome, reason = "rejected", "SOLIDWORKS RPC recovery requires controller attempt history"
                    elif counter(self.claim) > 0:
                        outcome, reason = "rejected", "SOLIDWORKS COM/RPC session lost; recovery attempt exhausted"
                elif status == SHUTDOWN_TIMEOUT:
                    reason = "SOLIDWORKS native deadline expired; retry after owned process cleanup"
                elif status in (UNSAFE_NATIVE_EXIT, CAPTURE_CONTRACT_FAILURE):
                    outcome = "rejected"
                    reason = (
                        "SOLIDWORKS owned exit could not be confirmed; operator recovery required"
                        if status == UNSAFE_NATIVE_EXIT else
                        "SOLIDWORKS capture contract failed; inspect retained primary and cleanup diagnostics"
                    )
                elif self.spec["kind"] == "capture.catalogue.solidworks.batch":
                    outcome, reason = "rejected", (
                        f"unclassified SOLIDWORKS capture worker exit {status}; inspect retained diagnostics"
                    )
        else:
            try:
                result = read_bounded(self.directory / "result.json")
                error = result_error(result, self.supervisor.registry.runners[self.spec["kind"]]["schema"])
                if error is None and "artifacts" in result and getattr(self.supervisor.adapter, "OutputArtifactsVersion", None) != 1:
                    error = "controller adapter does not support version 1 output artifacts"
            except (OSError, ValueError, UnicodeDecodeError) as problem:
                result, error = None, f"{type(problem).__name__}: {problem}"[:2048]
            if error is None:
                outcome, reason = result["outcome"], result["reason"]
            else:
                outcome = "rejected" if self.spec["kind"] == "capture.catalogue.solidworks.batch" else "retry"
                reason, result = f"invalid result: {error}"[:2048], None
        return outcome, reason, {"session_version": 1, "receipt": receipt, "result": result, "error": error, "stderr_tail": tail}

    def complete(self, exit_info):
        outcome, reason, payload = self.result_payload(self.exit_receipt(exit_info))
        try:
            return self.supervisor.settle(self, outcome, reason, payload)
        except InvalidOutput as problem:
            error = f"invalid output artifacts: {problem}"[:2048]
            outcome = "rejected" if self.spec["kind"] == "capture.catalogue.solidworks.batch" else "retry"
            return self.supervisor.settle(self, outcome, error, {**payload, "result": None, "error": error})

    def remove(self):
        if sys.platform == "win32" and self.process is not None:
            self.process.close()
        for capture in self.logs.values():
            capture.close()
        shutil.rmtree(self.directory, ignore_errors=True)
        if Path(self.claim_path).is_dir():
            shutil.rmtree(self.claim_path)
        else:
            Path(self.claim_path).unlink(missing_ok=True)
