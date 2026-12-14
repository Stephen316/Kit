import json
import os
import sys
import time
from pathlib import Path
from tempfile import gettempdir

session = Path(sys.argv[1])
if Path(gettempdir()).resolve() != (session / "work").resolve() or Path(os.environ["KIT_SESSION"]) != session:
    raise ValueError("weighted peer does not own its private session")
packet = json.loads((session / "job.json").read_text())
retry = packet["job"]["options"].get("retry_once") and packet["attempt"] == 1
time.sleep(0 if retry else packet["job"]["options"].get("hold_seconds", 12))
(session / "result.json").write_text(json.dumps({"outcome": "retry" if retry else "completed", "reason": "independently authored weighted protocol peer",
    "records": {"count": 1, "inputs": [], "tokenless": "lease_token" not in (session / "job.json").read_text()}}))
