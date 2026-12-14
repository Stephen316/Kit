from collections import Counter, deque
from contextlib import contextmanager
from dataclasses import dataclass, field
import ctypes.wintypes
import json
import math
import os
from threading import Condition, Event, Thread, local
import time
import winreg

import pywintypes
import win32api
import win32process

from ApplicationWorkers.WindowsIdentity import GET_PROCESS_TIMES
from EncoderRoundTrip.NativeAdmission import NativeAdmission
from NativeAcceptance.Records import WriteJson
from WindowsApi import KERNEL, require_success
from WindowsCpuLoad import system_cpu_times, ticks


GIB = 1024**3
MEMORY_RESERVE = 2 * GIB
INITIAL_INSTANCE_BYTES = 2 * GIB
REPRESENTATIVE_WORK_SAMPLES = 3
OFFLINE_WORKER_BYTES = GIB // 2
CPU_RESERVE = 1
SAMPLE_SECONDS = 1
CPU_WINDOW_SECONDS = 8
LOW_MEMORY_TIMEOUT = 45


class PerformanceInfo(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.wintypes.DWORD),
        ("commit_total", ctypes.c_size_t),
        ("commit_limit", ctypes.c_size_t),
        ("commit_peak", ctypes.c_size_t),
        ("physical_total", ctypes.c_size_t),
        ("physical_available", ctypes.c_size_t),
        ("system_cache", ctypes.c_size_t),
        ("kernel_total", ctypes.c_size_t),
        ("kernel_paged", ctypes.c_size_t),
        ("kernel_nonpaged", ctypes.c_size_t),
        ("page_size", ctypes.c_size_t),
        ("handles", ctypes.wintypes.DWORD),
        ("processes", ctypes.wintypes.DWORD),
        ("threads", ctypes.wintypes.DWORD),
    ]


KERNEL.K32GetPerformanceInfo.argtypes = [ctypes.POINTER(PerformanceInfo), ctypes.wintypes.DWORD]
KERNEL.K32GetPerformanceInfo.restype = ctypes.wintypes.BOOL


def memory_status():
    state = PerformanceInfo()
    state.size = ctypes.sizeof(state)
    require_success(KERNEL.K32GetPerformanceInfo(ctypes.byref(state), state.size))
    return {
        "total_physical_bytes": state.physical_total * state.page_size,
        "available_physical_bytes": state.physical_available * state.page_size,
        "commit_limit_bytes": state.commit_limit * state.page_size,
        "available_commit_bytes": max(0, state.commit_limit - state.commit_total) * state.page_size,
    }


def cpu_model():
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except OSError:
        return None


def process_counters(process):
    creation, exit_time, kernel, user = (ctypes.wintypes.FILETIME() for _ in range(4))
    arguments = [ctypes.byref(item) for item in (creation, exit_time, kernel, user)]
    if not GET_PROCESS_TIMES(process.handle, *arguments):
        return None
    cpu_seconds = (ticks(kernel) + ticks(user)) / 10**7
    try:
        memory = win32process.GetProcessMemoryInfo(process.handle)
    except pywintypes.error:
        return cpu_seconds, None, None, None, None
    return (
        cpu_seconds, memory["WorkingSetSize"], memory["PeakWorkingSetSize"],
        memory["PagefileUsage"], memory["PeakPagefileUsage"],
    )


@dataclass
class ProcessReading:
    process: object
    kind: str
    workload: tuple[str, int] | None
    peak_rss: int = 0
    peak_commit: int = 0
    previous_cpu: tuple[float, float] | None = None


@dataclass
class NativeProfile:
    completed: deque = field(default_factory=lambda: deque(maxlen=12))
    cpu_cores: float = 0.6


def workload_key(operation, file_count):
    if operation == "standby" and file_count == 0:
        return operation, 0
    if operation not in {"author", "edit", "reopen", "measure", "control"} or not 1 <= file_count <= 512:
        raise ValueError("invalid native resource workload")
    return operation, next(size for size in (1, 4, 8, 16, 32, 64, 128, 256, 512) if file_count <= size)


def startup_estimates(workload):
    operation, size = workload
    if size <= 1:
        return INITIAL_INSTANCE_BYTES, INITIAL_INSTANCE_BYTES
    rss_per_document = GIB // (8 if operation == "author" else 16)
    rss = INITIAL_INSTANCE_BYTES + max(0, size - 8) * rss_per_document
    if operation in ("author", "edit", "reopen"):
        commit = INITIAL_INSTANCE_BYTES + size * (GIB // 8)
        if operation == "author":
            commit += GIB // 8
    else:
        commit = rss
    return rss, commit


class DesktopCapacity:
    def __init__(self, output, ceiling):
        if ceiling < 1:
            raise ValueError("capacity ceiling must be positive")
        self.output = output
        self.ceiling = ceiling
        self.logical_cpus = os.cpu_count()
        affinity, _ = win32process.GetProcessAffinityMask(win32api.GetCurrentProcess())
        self.allowed_cpus = max(1, min(self.logical_cpus or 1, affinity.bit_count()))
        self.processor_model = cpu_model()
        self.single_group = KERNEL.GetActiveProcessorGroupCount() == 1
        self.condition = Condition()
        self.stopped = Event()
        self.thread = Thread(target=self.monitor, daemon=True, name="desktop-utilization")
        self.error = None
        self.launch_failure = None
        self.extended_exit_waits = set()
        self.summary = {}
        self.admitted = 0
        self.processes = {}
        self.cpu_ticks = deque()
        self.profiles = {}
        self.lanes = {}
        self.startup_ceiling = 2
        self.starting_pids = set()
        self.attached_pids = set()
        self.max_starting = 0
        self.max_attached = 0
        self.max_attached_work = 0
        self.waiting_workloads = Counter()
        self.native_admission = NativeAdmission(SAMPLE_SECONDS)
        self.admission_scope = local()
        self.latest = None
        self.time_started = time.monotonic()
        self.cpu_samples = 0
        self.cpu_sum = 0.0
        self.cpu_peak = 0.0
        self.min_available = None
        self.min_commit = None
        self.max_tracked_rss = 0
        self.max_running = 0
        self.max_tracked_work = 0
        self.measured_cpu_seconds = {}
        self.samples = 0
        self.admission_limited_samples = {"cpu": 0, "memory": 0, "commit": 0, "ceiling": 0, "sharing_cooldown": 0}
        self.resume_at = 0.0
        self.restore_ceiling_at = 0.0
        self.sharing_violations = 0
        self.author_failures = 0
        self.clean_reopen_failures = 0
        self.native_heap_failures = 0
        self.registration_timeouts = 0
        self.recent_registration_timeouts = deque()
        self.native_retry_resume_at = 0.0
        self.native_retry_restore_at = 0.0
        self.native_retry_ceiling = ceiling
        self.admission_limited_samples["native_retry_cooldown"] = 0
        self.author_resume_at = 0.0
        self.author_restore_at = 0.0
        self.author_ceiling = ceiling
        self.admission_limited_samples["author_cooldown"] = 0
        self.admission_limited_samples["exit_wait"] = 0
        self.admission_limited_samples["startup"] = 0
        self.waiters = 0
        self.offline_decision_count = 0
        self.offline_decisions = deque(maxlen=32)

    def __enter__(self):
        self.stream = (self.output / "DesktopUtilization.jsonl").open("x", encoding="utf-8")
        try:
            self.sample()
            self.thread.start()
        except BaseException:
            self.stream.close()
            raise
        return self

    def __exit__(self, error_type, *_):
        self.stopped.set()
        with self.condition:
            self.condition.notify_all()
        self.thread.join()
        self.stream.close()
        self.summary = {
            "processor_model": self.processor_model,
            "installed_logical_cpus": self.logical_cpus,
            "affinity_logical_cpus": self.allowed_cpus,
            "physical_memory_bytes": self.latest["total_physical_bytes"],
            "available_physical_bytes_min": self.min_available,
            "available_commit_bytes_min": self.min_commit,
            "commit_limit_bytes": self.latest["commit_limit_bytes"],
            "native_resource_estimates": self.resource_estimates(),
            "memory_reserve_bytes": MEMORY_RESERVE,
            "cpu_reserve_cores": CPU_RESERVE,
            "initial_instance_working_set_bytes": INITIAL_INSTANCE_BYTES,
            "sample_seconds": SAMPLE_SECONDS,
            "samples": self.samples,
            "worker_ceiling": self.ceiling,
            "max_admitted_instances": self.max_running,
            "max_tracked_work_instances": self.max_tracked_work,
            "native_startup_ceiling": self.startup_ceiling,
            "max_native_starting": self.max_starting,
            "max_native_attached": self.max_attached,
            "max_native_attached_work": self.max_attached_work,
            "native_startup_wait_samples": self.admission_limited_samples["startup"],
            "measured_process_cpu_seconds": {k: round(v, 3) for k, v in self.measured_cpu_seconds.items()},
            "host_busy_cores_mean": self.cpu_sum / self.cpu_samples if self.cpu_samples else None,
            "host_busy_cores_peak": self.cpu_peak if self.cpu_samples else None,
            "tracked_working_set_bytes_peak": self.max_tracked_rss,
            "limits_while_waiting_samples": self.admission_limited_samples,
            "native_admission": self.native_admission.snapshot(),
            "sharing_violations": self.sharing_violations,
            "author_infrastructure_failures": self.author_failures,
            "clean_reopen_failures": self.clean_reopen_failures,
            "native_heap_failures": self.native_heap_failures,
            "registration_timeouts": self.registration_timeouts,
            "offline_worker_budget_bytes": OFFLINE_WORKER_BYTES,
            "offline_decision_count": self.offline_decision_count,
            "recent_offline_decisions": list(self.offline_decisions),
            "monitor_error": str(self.error) if self.error is not None else None,
            "launch_failure": str(self.launch_failure) if self.launch_failure is not None else None,
        }
        WriteJson(self.output / "DesktopUtilization.json", self.summary)
        if self.error is not None and error_type is None:
            raise RuntimeError("desktop utilization sampling failed") from self.error

    def monitor(self):
        try:
            while not self.stopped.wait(SAMPLE_SECONDS):
                self.sample()
        except Exception as error:
            with self.condition:
                self.error = error
                self.condition.notify_all()

    def sample(self):
        with self.condition:
            memory = memory_status()
            now = time.monotonic()
            busy_cores = self.sample_cpu(now)
            rows = []
            cpu_loads = {}
            for pid, state in self.processes.items():
                values = process_counters(state.process)
                if values is None:
                    continue
                cpu_seconds, rss, observed_peak, commit, observed_commit_peak = values
                used = None
                if state.previous_cpu is not None:
                    previous_time, previous_cpu = state.previous_cpu
                    used = max(0.0, (cpu_seconds - previous_cpu) / (now - previous_time))
                state.peak_rss = max(state.peak_rss, observed_peak or 0)
                state.peak_commit = max(state.peak_commit, observed_commit_peak or 0)
                state.previous_cpu = now, cpu_seconds
                rows.append({
                    "pid": pid, "kind": state.kind, "workload": state.workload,
                    "native_startup_state": (
                        "starting" if pid in self.starting_pids else "attached" if pid in self.attached_pids else None
                    ),
                    "cpu_seconds": round(cpu_seconds, 4), "working_set_bytes": rss,
                    "peak_working_set_bytes": observed_peak, "commit_bytes": commit,
                    "peak_commit_bytes": observed_commit_peak,
                    "busy_cores": round(used, 3) if used is not None else None,
                })
                if state.workload is not None and used is not None:
                    cpu_loads.setdefault(state.workload, []).append(used)
            for workload, loads in cpu_loads.items():
                observed = max(0.2, min(self.allowed_cpus, sum(loads) / len(loads) * 1.15))
                profile = self.profiles[workload]
                profile.cpu_cores = profile.cpu_cores * 0.75 + observed * 0.25
            resource = {
                "elapsed_seconds": round(now - self.time_started, 3), "host_busy_cores": busy_cores,
                **memory,
                "native_resource_estimates": self.resource_estimates(),
                "admitted_work": self.admitted, "waiting_work": self.waiters, "owned_processes": rows,
                "effective_worker_ceiling": self.effective_ceiling(now),
                "native_admission": self.native_admission.snapshot(),
                "native_starting": len(self.starting_pids),
                "native_attached": len(self.attached_pids),
                "extended_exit_waits": len(self.extended_exit_waits),
                "sharing_cooldown_remaining_seconds": round(max(0.0, self.resume_at - now), 3),
                "author_cooldown_remaining_seconds": round(max(0.0, self.author_resume_at - now), 3),
                "native_retry_cooldown_remaining_seconds": round(max(0.0, self.native_retry_resume_at - now), 3),
            }
            self.latest = resource
            limitations = {self.limit(workload=workload) for workload in self.waiting_workloads}
            for limitation in limitations - {None}:
                self.admission_limited_samples[limitation] += 1
            self.samples += 1
            available = memory["available_physical_bytes"]
            self.min_available = available if self.min_available is None else min(available, self.min_available)
            commit_available = memory["available_commit_bytes"]
            self.min_commit = commit_available if self.min_commit is None else min(commit_available, self.min_commit)
            self.max_tracked_rss = max(self.max_tracked_rss, sum(row["working_set_bytes"] or 0 for row in rows))
            if busy_cores is not None:
                self.cpu_samples += 1
                self.cpu_sum += busy_cores
                self.cpu_peak = max(self.cpu_peak, busy_cores)
            self.stream.write(json.dumps(resource, separators=(",", ":")) + "\n")
            self.stream.flush()
            self.condition.notify_all()

    def sample_cpu(self, now):
        if not self.single_group:
            return None
        idle, total = system_cpu_times()
        self.cpu_ticks.append((now, idle, total))
        while len(self.cpu_ticks) > 2 and now - self.cpu_ticks[1][0] >= CPU_WINDOW_SECONDS:
            self.cpu_ticks.popleft()
        then, first_idle, first_total = self.cpu_ticks[0]
        if now - then < SAMPLE_SECONDS / 2 or not 0 <= idle - first_idle <= total - first_total:
            return None
        if total == first_total:
            return None
        fraction = 1 - (idle - first_idle) / (total - first_total)
        return round(fraction * (self.logical_cpus or self.allowed_cpus), 3)

    def effective_ceiling(self, now):
        sharing_ceiling = max(1, self.ceiling - int(now < self.restore_ceiling_at))
        ceiling = min(sharing_ceiling, self.author_ceiling) if now < self.author_restore_at else sharing_ceiling
        return min(ceiling, self.native_retry_ceiling) if now < self.native_retry_restore_at else ceiling

    def sharing_violation(self, attempt):
        delay = min(8, 2 ** (attempt + 1))
        with self.condition:
            now = time.monotonic()
            self.sharing_violations += 1
            self.resume_at = max(self.resume_at, now + delay)
            self.restore_ceiling_at = max(self.restore_ceiling_at, now + 15)
            self.condition.notify_all()
        return delay

    def author_failure(self, attempt):
        delay = min(8, 3 * (attempt + 1))
        with self.condition:
            now = time.monotonic()
            self.author_failures += 1
            ceiling = max(1, min(self.ceiling - 1, self.admitted - 1))
            self.author_ceiling = min(self.effective_ceiling(now), ceiling)
            self.author_resume_at = max(self.author_resume_at, now + delay)
            self.author_restore_at = max(self.author_restore_at, now + 15)
            self.condition.notify_all()
        return delay

    def native_retry_backoff(self, reason, attempt, *, operation=None):
        with self.condition:
            now = time.monotonic()
            if reason in {"registration_timeout", "owned_registration_timeout"}:
                self.registration_timeouts += 1
                while self.recent_registration_timeouts and now - self.recent_registration_timeouts[0] > 90:
                    self.recent_registration_timeouts.popleft()
                self.recent_registration_timeouts.append(now)
                if len(self.recent_registration_timeouts) < 2:
                    return {"delay_seconds": 0, "admitted_work": self.admitted}
            elif reason == "owned_native_heap_failure":
                self.native_heap_failures += 1
            elif operation == "author":
                self.author_failures += 1
            else:
                self.clean_reopen_failures += 1
            delay = min(8, 3 * (attempt + 1))
            ceiling = max(1, self.admitted * 3 // 4)
            self.native_retry_ceiling = min(self.effective_ceiling(now), ceiling)
            self.native_retry_resume_at = max(self.native_retry_resume_at, now + delay)
            self.native_retry_restore_at = max(self.native_retry_restore_at, now + 20)
            self.condition.notify_all()
            return {
                "delay_seconds": delay, "admitted_work": self.admitted,
                "temporary_worker_ceiling": self.native_retry_ceiling,
            }

    def estimate(self, workload):
        profile = self.profiles.get(workload)
        if profile is None:
            profile = self.profiles[workload] = NativeProfile()
        peaks = [
            (state.peak_rss, state.peak_commit)
            for state in self.processes.values() if state.workload == workload
        ]
        known = [*profile.completed, *peaks]
        startup_rss, startup_commit = (
            startup_estimates(workload) if len(profile.completed) < REPRESENTATIVE_WORK_SAMPLES else (0, 0)
        )
        rss = max(startup_rss, math.ceil(max((peak[0] for peak in known), default=0) * 1.25))
        commit = max(startup_commit, math.ceil(max((peak[1] for peak in known), default=0) * 1.25))
        return rss, commit, profile.cpu_cores

    def resource_estimates(self):
        result = []
        for workload, profile in sorted(self.profiles.items()):
            rss, commit, cpu = self.estimate(workload)
            startup_rss, startup_commit = startup_estimates(workload)
            result.append({
                "operation": workload[0], "max_files": workload[1],
                "successful_peak_samples": len(profile.completed),
                "startup_working_set_bytes": startup_rss, "startup_commit_bytes": startup_commit,
                "estimated_working_set_bytes": rss, "estimated_commit_bytes": commit,
                "estimated_cores": round(cpu, 3),
            })
        return result

    def pending_work(self):
        observed = {
            row["pid"]: row for row in self.latest["owned_processes"]
            if row["pid"] in self.processes
        } if self.latest is not None else {}
        pending_cpu = live_cpu = reserved_rss = reserved_commit = 0
        for workload, pid in self.lanes.values():
            rss, commit, cores = self.estimate(workload)
            row = observed.get(pid)
            if row is None:
                pending_cpu += cores
                reserved_rss += rss
                reserved_commit += commit
            else:
                live_cpu += cores
                reserved_rss += max(0, rss - (row["working_set_bytes"] or 0))
                reserved_commit += max(0, commit - (row["commit_bytes"] or 0))
        return pending_cpu, live_cpu, reserved_rss, reserved_commit

    def offline_width(self, ready_count, ceiling=None):
        if ready_count < 0 or ceiling is not None and ceiling < 1:
            raise ValueError("offline worker planning requires a nonnegative task count and positive ceiling")
        if not ready_count:
            return 0
        with self.condition:
            snapshot = self.latest or memory_status()
            available = snapshot["available_physical_bytes"]
            commit_available = snapshot["available_commit_bytes"]
            busy = snapshot.get("host_busy_cores")
            pending_cpu, _, reserved, reserved_commit = self.pending_work()
            usable_cores = max(1, self.allowed_cpus - CPU_RESERVE)
            if busy is None:
                cpu_slots = min(2, usable_cores)
            else:
                cpu_slots = max(1, math.floor(usable_cores - busy - pending_cpu))
            memory_slots = max(1, min(
                available - MEMORY_RESERVE - reserved, commit_available - MEMORY_RESERVE - reserved_commit
            ) // OFFLINE_WORKER_BYTES)
            width = min(ready_count, ready_count if ceiling is None else ceiling, cpu_slots, memory_slots)
            self.offline_decision_count += 1
            self.offline_decisions.append({
                "elapsed_seconds": round(time.monotonic() - self.time_started, 3),
                "ready": ready_count, "ceiling": ceiling, "selected_workers": width,
                "available_physical_bytes": available, "host_busy_cores": busy,
                "cpu_slots": cpu_slots, "memory_slots": memory_slots, "reserved_native_bytes": reserved,
                "available_commit_bytes": commit_available, "reserved_native_commit_bytes": reserved_commit,
            })
            return width

    def defer_for_exit(self, process):
        with self.condition:
            self.extended_exit_waits.add(process)
            self.condition.notify_all()

    def resume_after_exit_wait(self, process):
        with self.condition:
            self.extended_exit_waits.discard(process)
            self.native_admission.reconsider()
            self.condition.notify_all()

    def block_launches(self, error):
        with self.condition:
            if self.launch_failure is None:
                self.launch_failure = error
            self.condition.notify_all()

    def limit(self, memory=None, *, workload=("measure", 1)):
        if self.extended_exit_waits or self.launch_failure is not None:
            return "exit_wait"
        now = time.monotonic()
        if now < self.native_retry_resume_at:
            return "native_retry_cooldown"
        if now < self.author_resume_at:
            return "author_cooldown"
        if now < self.resume_at:
            return "sharing_cooldown"
        if self.admitted >= self.effective_ceiling(now):
            return "ceiling"
        if len(self.starting_pids) >= self.startup_ceiling:
            return "startup"
        pending_cpu, live_cpu, reserved_rss, reserved_commit = self.pending_work()
        rss, commit, cores = self.estimate(workload)
        memory = self.latest if memory is None else memory
        if memory["available_physical_bytes"] < MEMORY_RESERVE + rss + reserved_rss:
            return "memory"
        if memory["available_commit_bytes"] < MEMORY_RESERVE + commit + reserved_commit:
            return "commit"
        usable_cores = max(1, self.allowed_cpus - CPU_RESERVE)
        busy = self.latest["host_busy_cores"]
        if busy is None:
            busy = 0 if self.single_group else live_cpu
        if self.admitted and busy + pending_cpu + cores > usable_cores:
            return "cpu"
        return None

    @contextmanager
    def cancel_on(self, cancelled):
        previous = getattr(self.admission_scope, "cancelled", None)
        self.admission_scope.cancelled = cancelled
        try:
            yield
        finally:
            self.admission_scope.cancelled = previous

    def cancel_admissions(self, cancelled):
        with self.condition:
            cancelled.set()
            self.condition.notify_all()

    @contextmanager
    def admit(self, launch=None, *, operation="measure", file_count=1):
        workload = workload_key(operation, file_count)
        cancelled = getattr(self.admission_scope, "cancelled", None)
        lane = object()
        with self.condition:
            ticket = self.native_admission.enqueue(workload, time.monotonic())
            self.waiters += 1
            self.waiting_workloads[workload] += 1
            self.condition.notify_all()
            low_memory_since = None
            granted = False
            try:
                while True:
                    if self.launch_failure is not None:
                        raise RuntimeError("native launches blocked after unconfirmed owned process exit") from self.launch_failure
                    if self.error is not None or self.stopped.is_set():
                        raise RuntimeError("desktop utilization monitor is unavailable") from self.error
                    if cancelled is not None and cancelled.is_set():
                        raise RuntimeError("native verification admission was cancelled")
                    now = time.monotonic()
                    if self.native_admission.select(now) is not ticket:
                        self.condition.wait(timeout=SAMPLE_SECONDS)
                        continue
                    # Evaluate subclass admission hooks in the selected waiter's own thread.
                    limit = self.limit(memory_status() if launch is not None else None, workload=workload)
                    delay = SAMPLE_SECONDS
                    if limit is None:
                        launched, delay = launch() if launch is not None else (None, 0)
                        if not delay:
                            pid = launched[1].pid if launched is not None else None
                            if pid is not None:
                                self.starting_pids.add(pid)
                                self.max_starting = max(self.max_starting, len(self.starting_pids))
                            self.lanes[lane] = (workload, pid)
                            self.admitted += 1
                            self.max_running = max(self.max_running, self.admitted)
                            granted = True
                            break
                    now = time.monotonic()
                    if limit in ("memory", "commit") and not self.admitted:
                        if low_memory_since is None:
                            low_memory_since = now
                        elif now - low_memory_since >= LOW_MEMORY_TIMEOUT:
                            raise RuntimeError("physical memory or Windows commit headroom remained below the desktop launch reserve for 45 seconds")
                    else:
                        low_memory_since = None
                    self.native_admission.defer(ticket, limit or "launch_spacing", now, delay)
                    self.condition.notify_all()
                    self.condition.wait(timeout=min(delay, SAMPLE_SECONDS))
            finally:
                self.native_admission.finish_wait(ticket, time.monotonic(), granted)
                self.waiters -= 1
                self.waiting_workloads[workload] -= 1
                if not self.waiting_workloads[workload]:
                    del self.waiting_workloads[workload]
                self.condition.notify_all()
        try:
            yield launched
        finally:
            with self.condition:
                self.admitted -= 1
                del self.lanes[lane]
                self.native_admission.reconsider()
                self.condition.notify_all()

    def note_native_lifetime(self, role, life):
        with self.condition:
            self.native_admission.note_lifetime(role, life)

    def track(self, process, kind):
        with self.condition:
            workload = next((workload for workload, pid in self.lanes.values() if pid == process.pid), None)
            self.processes[process.pid] = ProcessReading(process, kind, workload)
            self.max_tracked_work = max(
                self.max_tracked_work, sum(state.kind == "work" for state in self.processes.values())
            )

    def attached(self, process):
        with self.condition:
            pid = process.pid
            reading = self.processes.get(pid)
            if pid not in self.starting_pids or reading is None or reading.process is not process:
                raise ValueError("native attachment does not belong to an admitted startup")
            self.starting_pids.remove(pid)
            self.attached_pids.add(pid)
            self.max_attached = max(self.max_attached, len(self.attached_pids))
            self.max_attached_work = max(
                self.max_attached_work,
                sum(self.processes[pid].kind == "work" for pid in self.attached_pids),
            )
            self.condition.notify_all()

    def untrack(self, process, *, representative=True):
        with self.condition:
            state = self.processes.pop(process.pid, None)
            self.starting_pids.discard(process.pid)
            self.attached_pids.discard(process.pid)
            self.native_admission.reconsider()
            self.condition.notify_all()
            if state is not None:
                values = process_counters(process)
                if values is not None or state.previous_cpu is not None:
                    cpu_seconds = values[0] if values is not None else state.previous_cpu[1]
                    self.measured_cpu_seconds[state.kind] = (
                        self.measured_cpu_seconds.get(state.kind, 0.0) + cpu_seconds
                    )
                if values is not None:
                    state.peak_rss = max(state.peak_rss, values[2] or 0)
                    state.peak_commit = max(state.peak_commit, values[4] or 0)
                if representative and state.workload is not None and state.peak_rss and state.peak_commit:
                    self.profiles[state.workload].completed.append((state.peak_rss, state.peak_commit))
