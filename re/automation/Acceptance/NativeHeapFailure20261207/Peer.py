import ctypes
import json
from pathlib import Path
import sys
import time

mode, folder, pid = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
if mode == "application":
    while not (folder / "Crash").exists():
        time.sleep(0.01)
    ctypes.windll.kernel32.ExitProcess(0xC0000374)
else:
    request = json.loads((folder / "Request.json").read_text())
    (folder / "Attached.json").write_text(json.dumps({"pid": pid, "nonce": request["nonce"]}))
    while not (folder / "Observed").exists():
        time.sleep(0.01)
    chosen = (folder / "PeerMode").read_text()
    if chosen == "success":
        (folder / "Worker.json").write_text(json.dumps({"pid": pid, "nonce": request["nonce"], "documents_at_stop": 0, "peer_protocol": True}))
    else:
        failure = {"type": "ValueError" if chosen == "validation" else "AttributeError", "error": "invalid source" if chosen == "validation" else "<unknown>.Name", "retryable": False}
        (folder / "Failure.json").write_text(json.dumps(failure))
        raise SystemExit(1)
