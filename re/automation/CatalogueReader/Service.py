from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

from CatalogueReader.Claim import ClaimCancelled, ReaderClaim
from CatalogueReader.Config import configure_reader, configure_workers, parallel_workers, uses_solidworks
from CatalogueReader.Budget import ReaderBudget
from InferenceSession import read_session
from Sessions import read_bounded, write_private
from SolidworksReadClient import SolidworksReadClient


class CatalogueReader:
    def __init__(self, directory, root, config, reserve=None, *, parallel=True):
        self.directory = Path(directory).resolve()
        self.root = Path(root).resolve()
        self.config = Path(config).resolve()
        self.client = None
        self.thread = None
        self.stop = Event()
        self.endpoint = None
        self.failures = []
        self.budget = None
        self.scope = None
        self.reserve = reserve
        self.reserved_memory = 0
        self.cancelled = None
        self.parallel = parallel
        self.cancellations = []
        self.identity = None

    def __enter__(self):
        if not uses_solidworks(self.directory):
            return self
        workers = parallel_workers(self.config) if self.parallel else 1
        if workers > 1:
            self.config = configure_workers(self.config, self.directory / "ReaderWorkers" / uuid4().hex)
            write_private(self.directory / "SolidworksReaderPool.json", {
                "mode": "worker_processes", "worker_ceiling": workers,
                "memory_accounting": "supervisor_session_process_group",
                "shared_reader": False, "configuration": str(self.config),
            })
            return self
        self.endpoint = self.directory / "ReaderSessions" / uuid4().hex
        self.endpoint.mkdir(mode=0o700, parents=True)
        (self.endpoint / "Requests").mkdir(mode=0o700)
        (self.endpoint / "Responses").mkdir(mode=0o700)
        self.config, scope, limits, self.reserved_memory = configure_reader(self.config, self.endpoint, self.reserve)
        self.scope = scope.resolve()
        scope.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.client = SolidworksReadClient(self.root, inference_root=scope)
        try:
            self.budget = ReaderBudget(self.client, limits)
            self.client.on_process = self.budget.start
            self.client.on_close = self.budget.close
            self.client.__enter__()
            self.budget.check()
            self.identity = dict(self.client.ready)
            write_private(self.endpoint / "Endpoint.json", self.client.ready)
            self.thread = Thread(target=self.serve, name="catalogue-reader", daemon=True)
            self.thread.start()
            return self
        except BaseException:
            if self.budget is not None:
                self.budget.close()
            self.client.close()
            raise

    def serve(self):
        requests = self.endpoint / "Requests"
        responses = self.endpoint / "Responses"
        while not self.stop.is_set():
            for request in sorted(requests.glob("*.json")):
                if self.stop.is_set():
                    break
                if request.is_symlink() or not request.is_file() or request.resolve() != request:
                    continue
                response = responses / request.name
                try:
                    value = read_bounded(request, 8192)
                    if set(value) != {"session"}:
                        raise ValueError("invalid resident catalogue request")
                    session = Path(value["session"])
                    if not session.is_absolute() or session.resolve(strict=True) != session or not session.is_relative_to(self.scope):
                        raise ValueError("resident request is outside the owned supervisor sessions")
                    packet, _ = read_session(session)
                    claim = ReaderClaim(self.scope, session, packet)
                    result = self.run_claim(session, packet["job"]["kind"], claim)
                    value = {"status": "ok", "result": result}
                except ClaimCancelled as error:
                    value = {"status": "cancelled", "error": str(error)[:2048]}
                except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError) as error:
                    self.failures.append(str(error)[:2048])
                    value = {"status": "error", "error": str(error)[:2048]}
                try:
                    write_private(response, {**value, "pid": self.identity["pid"], "sdk_revision": self.identity["sdk_revision"]})
                finally:
                    request.unlink(missing_ok=True)
            self.stop.wait(0.05)

    def run_claim(self, session, kind, claim):
        if self.cancelled is not None:
            self.restart_reader()
            claim.check()
        target = session / "result.json"
        if target.exists() or target.is_symlink():
            raise ValueError("resident inference session already has a result")
        self.budget.select(kind)
        finished = Event()
        cancellation = []
        process = self.client.process

        def watch():
            while not finished.wait(0.1):
                try:
                    if self.stop.is_set():
                        raise ClaimCancelled("resident reader owner stopped")
                    claim.check()
                except (OSError, ValueError, TypeError, KeyError) as error:
                    cancellation.append(error)
                    try:
                        self.budget.close()
                    finally:
                        self.client.kill(process)
                    return

        monitor = Thread(target=watch, name="catalogue-reader-claim", daemon=True)
        monitor.start()
        try:
            try:
                result = self.client.inference(session)
                claim.check()
                self.budget.check()
            finally:
                finished.set()
                monitor.join()
                if cancellation:
                    error = cancellation[0]
                    if isinstance(error, ClaimCancelled):
                        self.cancelled = str(error)
                        self.cancellations.append({"pid": self.client.reader_pid, "reason": str(error)})
                        raise error
                    raise RuntimeError("resident runner claim could not be verified") from error
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return result

    def restart_reader(self):
        if self.stop.is_set():
            raise ClaimCancelled("resident reader owner stopped")
        self.budget.check()
        requests, peak, limits = self.client.requests, self.budget.peak, self.budget.limits
        self.client.close()
        client = SolidworksReadClient(self.root, inference_root=self.scope)
        client.requests = requests
        budget = ReaderBudget(client, limits)
        budget.peak = peak
        client.on_process = budget.start
        client.on_close = budget.close
        try:
            client.__enter__()
            budget.check()
            if any(client.ready[key] != self.identity[key] for key in ("sdk_revision", "reader_state_sha256")):
                raise ValueError("replacement reader source differs from its owned endpoint")
        except BaseException:
            client.kill()
            client.close()
            raise
        self.client, self.budget = client, budget
        self.cancelled = None

    def __exit__(self, kind, value, trace):
        if self.client is None:
            return
        self.stop.set()
        if kind is not None and self.client.process is not None:
            self.client.kill()
        if self.thread is not None:
            self.thread.join(timeout=5)
            if self.thread.is_alive():
                if self.client.process is not None:
                    self.client.kill()
                self.thread.join(timeout=10)
                if self.thread.is_alive():
                    raise RuntimeError("resident reader owner could not stop its request thread")
        self.budget.close()
        self.client.close()
        report = {**self.client.ready, "requests": self.client.requests, "returncode": self.client.returncode, "failures": self.failures, "directory": str(self.endpoint), "reader_peak_memory_bytes": self.budget.peak, "memory_limits_mib": self.budget.limits, "memory_failure": self.budget.failure, "resident_reserved_memory_mib": self.reserved_memory, "cancelled": self.cancelled, "cancellations": self.cancellations, "endpoint_identity": self.identity}
        write_private(self.endpoint / "Stopped.json", report)
        write_private(self.directory / "SolidworksReaderSession.json", report)
        if kind is None and ((self.client.returncode != 0 and self.cancelled is None) or self.failures or self.budget.failure):
            raise RuntimeError("resident reader lifetime failed; inspect SolidworksReaderSession.json")
