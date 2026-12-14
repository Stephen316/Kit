import json
import subprocess
from contextlib import contextmanager
from threading import Event, Thread, Timer
from uuid import uuid4


@contextmanager
def batch_probe(tree, image, probe, *, stop=None):
    name = "kit-codec-" + uuid4().hex
    argv = [
        "docker", "run", "--rm", "-i", "--pull=never", "--name", name, "--network=none",
        "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--user=65534:65534", "--pids-limit=2", "--memory=1g", "--cpus=1",
        "--log-driver=none", "--ipc=none",
        "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "PYTHONPATH=/kit/src:/kit/Cli",
        "--volume", f"{tree}:/kit:ro",
        "--volume", f"{probe}:/probe.py:ro", "--entrypoint", "python", image,
        "/probe.py", "--batch",
    ]
    with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        finished = Event()
        def watch():
            while not finished.wait(0.1):
                if stop is not None and stop():
                    process.kill()
                    return
        monitor = Thread(target=watch, daemon=True)
        monitor.start()
        def replay(raw):
            if stop is not None and stop():
                raise InterruptedError("offline replay paused")
            timer = Timer(120, process.kill)
            timer.start()
            try:
                process.stdin.write(len(raw).to_bytes(8, "big"))
                process.stdin.write(raw)
                process.stdin.flush()
                frame = process.stdout.readline(64 * 1024 * 1024 + 1)
            finally:
                timer.cancel()
                timer.join()
            if not frame.endswith(b"\n") or len(frame) > 64 * 1024 * 1024:
                raise ValueError("qualification container returned an incomplete or oversized frame")
            return json.loads(frame)

        clean_exit = False
        try:
            yield replay
            process.stdin.close()
            timer = Timer(30, process.kill)
            timer.start()
            try:
                if process.stdout.read(1) or process.wait(timeout=30):
                    raise ValueError("qualification container failed to close cleanly")
                clean_exit = True
            finally:
                timer.cancel()
                timer.join()
        finally:
            finished.set()
            monitor.join()
            if not clean_exit:
                if process.poll() is None:
                    process.kill()
                subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=30)
