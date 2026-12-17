import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run():
    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "watch.jsonl"
        program = """
import subprocess,sys,time
from pathlib import Path
from LeaseWatch import LeaseWatch
watch = LeaseWatch(Path(sys.argv[1]), interval=0.05, threshold=0.15)
watch.start()
try:
    for _ in range(5):
        watch.progress()
        time.sleep(0.03)
    assert not Path(sys.argv[1]).exists()
    subprocess.run([sys.executable, '-c', 'import time; time.sleep(0.5)'], check=True)
    watch.progress()
finally:
    watch.close()
assert watch.error is None, watch.error
assert not watch.thread.is_alive()
"""
        subprocess.run(
            [sys.executable, "-c", program, str(output)],
            cwd=Path(__file__).parent,
            check=True,
            timeout=15,
        )
        records = [json.loads(line) for line in output.read_text().splitlines()]
        assert records
        assert all(record["event"] == "supervisor_loop_delayed" for record in records)
        assert all(record["monotonic_gap_seconds"] >= 0.15 for record in records)
        assert any(
            frame["function"] in ("wait", "_wait", "_communicate")
            for record in records for frame in record["stack"]
        )
        assert all(
            "/" not in frame["file"] and "\\" not in frame["file"]
            for record in records for frame in record["stack"]
        )
        print(json.dumps({"outcome": "passed", "delayed_samples": len(records)}))


if __name__ == "__main__":
    run()
