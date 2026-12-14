import json
import hashlib
from pathlib import Path
import subprocess
import sys
import time
from threading import Lock

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "re/automation")]
from EncoderRoundTrip.DesktopProcess import DesktopProcess
import EncoderRoundTrip.DesktopSession as sessions
from EncoderRoundTrip.DesktopSession import DesktopSession, DesktopGroupFailure

PEER = Path(__file__).with_name("Peer.py")

class ApplicationPeer(DesktopProcess):
    def __init__(self, folder, mode):
        self.folder = folder
        self.mode = mode
        super().__init__([sys.executable, str(PEER), "application", str(folder), "0"], ROOT)
    def kill(self):
        if self.mode in {"heap", "validation"}:
            (self.folder / "Crash").touch()
            self.wait(timeout=10)
            return False
        return super().kill()

class PeerSession(DesktopSession):
    def __init__(self, directory, modes):
        self.directory = directory
        self.attempts = len(modes)
        self.modes = modes
        self.index = 0
        self.keep_ready = False
        self.capacity = None
        self.attempt_ledger = None
        self.desktop_save_campaign = "peer-only"
        self.launch_lock = Lock()
        self.launch_failure = None
    def stage(self, request, payload, inputs):
        folder, token = super().stage(request, payload, inputs)
        self.mode = self.modes[self.index]
        self.index += 1
        self.folder = folder
        (folder / "PeerMode").write_text(self.mode)
        return folder, token
    def observe_attachment(self, process, folder, nonce, record):
        observed = super().observe_attachment(process, folder, nonce, record)
        if observed:
            (folder / "Observed").touch()
        return observed
    def launch(self):
        return time.time(), ApplicationPeer(self.folder, self.mode)

def worker(folder, pid, log, **options):
    return DesktopProcess([sys.executable, str(PEER), "worker", str(folder), str(pid)], ROOT, stdout=log)

sessions.worker_process = worker
out = Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=False)
results = []
for name, modes, expected in [("retry", ["heap", "success"], "passed"), ("exhaust", ["heap", "heap"], "retry_exhausted"), ("alive", ["alive"], "blocked"), ("validation", ["validation"], "blocked")]:
    directory = out / name
    directory.mkdir()
    client = PeerSession(directory, modes)
    payload = b"owned process protocol input; not a CAD document"
    pin = hashlib.sha256(payload).hexdigest()
    request = {"operation": "edit", "items": [{"source": "Part0000Source.SLDPRT", "source_sha256": pin, "role": "candidate", "configuration": None}]}
    try:
        folder, result = client.run(request, inputs=(payload,))
        assert expected == "passed" and result["peer_protocol"] is True
        status = "passed"
    except DesktopGroupFailure as error:
        assert expected == error.kind
        status = error.kind
    except RuntimeError:
        assert expected == "blocked"
        status = "blocked"
    lifetimes = [json.loads(p.read_text()) for p in directory.glob("session-*/Lifetime.json")]
    assert len(lifetimes) == len(modes)
    assert len({(r["pid"], r["started"]) for r in lifetimes}) == len(modes)
    assert all(hashlib.sha256(p.read_bytes()).hexdigest() == pin for p in directory.glob("session-*/Part0000Source.SLDPRT"))
    assert all(r["exit_observed"] is True for r in lifetimes)
    if name in {"retry", "exhaust"}:
        assert all(r["native_retry_backoff"]["reason"] == "owned_native_heap_failure" for r in lifetimes if not r.get("forced_stop"))
    if name in {"alive", "validation"}:
        assert all("native_retry_backoff" not in r for r in lifetimes)
    results.append({"case": name, "status": status, "lifetimes": lifetimes})
(out / "Proof.json").write_text(json.dumps({"native_cad_launches": 0, "scope": "real owned Python process protocol peers; not CAD acceptance", "cases": results}, indent=2))
print(json.dumps({"passed": len(results), "native_cad_launches": 0}))
