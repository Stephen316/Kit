# SPDX-License-Identifier: MIT
from dataclasses import dataclass
from pathlib import Path
from tempfile import mkdtemp
from threading import Event, Thread
from time import monotonic, time

from ApplicationWorkers.WindowsIdentity import creation_time
from EncoderRoundTrip.DesktopCapacity import memory_status
from EncoderRoundTrip.DesktopSession import stop_owned


@dataclass
class StandbyProcess:
    process: object
    created: int
    started: float
    deadline: float
    ready: float | None = None
    streams: tuple = ()


class DesktopStandby:
    def __init__(self, desktop, target):
        self.desktop = desktop
        self.capacity = desktop.capacity
        self.target = target
        self.available = []
        self.retiring = []
        self.stop = Event()
        self.initialized = Event()
        self.thread = None

    def __enter__(self):
        if self.target:
            self.thread = Thread(target=self.run, name="catalogue-standby")
            self.thread.start()
            try:
                self.initialized.wait()
            except BaseException:
                self.stop.set()
                self.thread.join()
                raise
        return self

    def __exit__(self, failure, *_):
        if self.thread is not None:
            self.stop.set()
            self.thread.join()
            if failure is None and self.capacity.launch_failure is not None:
                raise RuntimeError("could not confirm owned native exit") from self.capacity.launch_failure

    def retire(self, entry, reason):
        self.available.remove(entry)
        self.capacity.ready_standby.discard(entry.process.pid)
        self.retiring.append((entry, reason))

    def take(self, author_created, commit_limit):
        credit = self.capacity.standby_credit_pid()
        if credit is not None:
            entry = next(item for item in self.available if item.process.pid == credit)
            if entry.process.poll() is not None:
                self.retire(entry, "idle_exit")
            elif commit_limit is not None or (author_created is not None and entry.created <= author_created):
                self.retire(entry, "ineligible_for_phase")
            elif self.desktop.observe_hang(entry.process, entry.created) is None:
                if entry.process.poll() is not None:
                    self.retire(entry, "idle_exit")
                    return None, True
                self.capacity.phase_event("standby_assigned", "", pid=entry.process.pid, created=entry.created)
                self.available.remove(entry)
                self.capacity.ready_standby.remove(credit)
                return entry, False
            return None, True
        if (self.capacity.admitted + self.capacity.standby_count()
                < self.capacity.effective_ceiling(monotonic())):
            return None, False
        if self.available and not self.retiring:
            entry = next((item for item in self.available if commit_limit is not None
                          or (author_created is not None and item.created <= author_created)), None)
            if entry is not None:
                self.retire(entry, "ineligible_for_phase")
        return None, True

    def refresh(self, pythoncom):
        now = monotonic()
        table = pythoncom.GetRunningObjectTable()
        for entry in list(self.available):
            cad = entry.process
            if cad.poll() is not None:
                self.retire(entry, "idle_exit")
                continue
            hang = self.desktop.observe_hang(cad, entry.created)
            if hang is not None and hang["seconds"] >= min(10, self.desktop.hung_seconds):
                self.retire(entry, "idle_hang")
            elif entry.ready is None:
                if now >= entry.deadline:
                    self.retire(entry, "idle_registration_timeout")
                elif hang is None and table.IsRunning(pythoncom.CreateItemMoniker(None, f"SolidWorks_PID_{cad.pid}")) == 0:
                    entry.ready = now
                    self.capacity.starting_pids.discard(cad.pid)
                    self.capacity.ready_standby.add(cad.pid)
                    self.capacity.phase_event("standby_ready", "", pid=cad.pid, created=entry.created)

    def refill(self):
        capacity = self.capacity
        now = monotonic()
        memory = memory_status()
        floor = capacity.pressure_reserve_bytes
        low = any(memory[key] < floor for key in ("available_physical_bytes", "available_commit_bytes"))
        blocked = any(capacity.limit(memory, workload=workload) in {"memory", "commit"}
                      for workload in capacity.waiting_workloads)
        if self.available and (low or blocked):
            self.retire(self.available[-1], "idle_pressure" if low else "phase_headroom")
        if (low or blocked or self.retiring or capacity.error is not None or capacity.stopped.is_set()
                or len(self.available) >= self.target
                or capacity.admitted + capacity.standby_count() >= capacity.effective_ceiling(now)
                or capacity.limit(memory, workload=("standby", 0)) is not None
                or self.desktop.launch_delay()):
            return
        started = time()
        folder = Path(mkdtemp(prefix="standby-start-", dir=self.desktop.root))
        streams = []
        try:
            cad = self.desktop.start_native(folder=folder, streams=streams)
        except OSError as error:
            capacity.phase_event("standby_launch_failed", "", failure=str(error))
            return
        entry = StandbyProcess(cad, 0, started, monotonic()+120, streams=tuple(streams))
        self.available.append(entry)
        capacity.track(cad, "standby")
        capacity.starting_pids.add(cad.pid)
        capacity.max_starting = max(capacity.max_starting, len(capacity.starting_pids))
        entry.created = int(creation_time(cad.handle).split(":", 1)[1])
        capacity.phase_event("standby_started", "", pid=cad.pid, created=entry.created)

    def cleanup(self, pending):
        for entry, reason in pending:
            cad = entry.process
            life = {"operation": "standby", "pid": cad.pid, "created": entry.created,
                    "started": entry.started, "standby_discard_reason": reason}
            try:
                folder = Path(mkdtemp(prefix="standby-", dir=self.desktop.root))
                stop_owned(cad, folder, life, self.capacity, on_unconfirmed=self.capacity.block_launches)
            except Exception as error:
                if not life.get("exit_observed"):
                    self.capacity.block_launches(error)
                    if cad.handle is not None:
                        try:
                            self.capacity.untrack(cad, representative=False)
                        finally:
                            cad.close()
                life["cleanup_failure"] = str(error)
            finally:
                for stream in entry.streams:
                    stream.thread.join(timeout=0.25)
                self.desktop.release_hang(cad.pid)
                with self.capacity.condition:
                    self.capacity.phase_event("standby_discarded", "", **life)
                    self.capacity.condition.notify_all()

    def run(self):
        capacity = self.capacity
        try:
            import pythoncom

            pythoncom.CoInitialize()
            try:
                while not self.stop.is_set():
                    with capacity.condition:
                        self.refresh(pythoncom)
                        self.refill()
                        pending = self.retiring
                        self.retiring = []
                        capacity.condition.notify_all()
                    self.initialized.set()
                    self.cleanup(pending)
                    self.stop.wait(.25)
            finally:
                pythoncom.CoUninitialize()
        except Exception as error:
            with capacity.condition:
                capacity.phase_event("standby_monitor_failed", "", failure=str(error))
        finally:
            self.initialized.set()
            with capacity.condition:
                for entry in list(self.available):
                    self.retire(entry, "pool_closed")
            self.cleanup(self.retiring)
