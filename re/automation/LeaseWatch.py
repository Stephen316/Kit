import json
import os
import sys
import threading
import time
from pathlib import Path


class LeaseWatch:
    def __init__(self, path, *, interval=1.0, threshold=5.0):
        self.path = Path(path)
        self.interval = interval
        self.threshold = threshold
        self.owner = threading.get_ident()
        self.last = (time.monotonic(), time.time())
        self.stopped = threading.Event()
        self.thread = threading.Thread(target=self.observe, name="lease-watch", daemon=True)
        self.error = None

    def start(self):
        try:
            self.thread.start()
        except (OSError, RuntimeError) as error:
            self.error = type(error).__name__

    def progress(self):
        self.last = (time.monotonic(), time.time())

    def close(self):
        self.stopped.set()
        if self.thread.ident is not None:
            self.thread.join(timeout=2)

    def observe(self):
        next_report = 0
        try:
            while not self.stopped.wait(self.interval):
                now = time.monotonic()
                previous, wall = self.last
                if now - previous < self.threshold or now < next_report:
                    continue
                next_report = now + self.threshold
                frame = sys._current_frames().get(self.owner)
                stack = []
                while frame is not None and len(stack) < 24:
                    stack.append({"file": Path(frame.f_code.co_filename).name,
                                  "function": frame.f_code.co_name, "line": frame.f_lineno})
                    frame = frame.f_back
                record = {"event": "supervisor_loop_delayed", "at": time.time(),
                          "pid": os.getpid(), "thread": self.owner,
                          "last_pass_at": wall, "monotonic_gap_seconds": now - previous,
                          "wall_gap_seconds": time.time() - wall, "stack": stack}
                with self.path.open("a", encoding="utf-8") as output:
                    output.write(json.dumps(record, separators=(",", ":")) + "\n")
        except Exception as error:
            self.error = type(error).__name__
