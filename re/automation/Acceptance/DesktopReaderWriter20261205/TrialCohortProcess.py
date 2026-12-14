import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from EncoderRoundTrip.DesktopReopens import prepare_reopens


ROLE_COUNT = 4
TRIAL_COUNT = 6


def scenario_path(index):
    return f"Part{index:04}Source.SLDPRT"


def digest(data):
    return hashlib.sha256(data).hexdigest()


class FixtureSession:
    def __init__(self, base, rejected_reopen=None):
        self.base = base
        self.rejected_reopen = rejected_reopen
        self.reopens = []

    def run(self, request, *, inputs):
        items = request["items"]
        operation = request["operation"]
        folder = Path(tempfile.mkdtemp(dir=self.base))
        editor = operation == "edit"
        if not editor:
            self.reopens.append(tuple(item["source"] for item in items))
        rows = []
        saves = []
        for source, item in zip(inputs, items, strict=True):
            content = source.read_bytes()
            if digest(content) != item["source_sha256"]:
                raise ValueError("fixture staged a different payload")
            measurement = {
                "bodies": [{"volume_mm3": 1.0, "center_mm": [0.0, 0.0, 0.0]}],
                "features": [{"health": 0, "message": ""}],
            }
            row = {
                "group_source": item["source"],
                "source_sha256": item["source_sha256"],
                "requested_configuration": item["configuration"],
                "status": "measured",
                "load_errors": [],
                "load_warnings": [4] if item["source"] == self.rejected_reopen else [],
                "opened": measurement,
                "rebuilt": measurement,
                "edits": [],
            }
            if editor:
                edit = Path(item["source"]).stem + "-edit-0.SLDPRT"
                saves.extend((str(source), str(folder / edit)))
                row["edits"].append({"saved": edit})
            rows.append(row)
        started = time.time()
        command = [sys.executable, "-B", __file__, "--save-fixtures", *saves]
        with subprocess.Popen(command) as worker:
            pid = worker.pid
            exit_code = worker.wait(timeout=10)
        if exit_code:
            raise RuntimeError("fixture process failed")
        return folder, {
            "pid": pid,
            "nonce": folder.name,
            "documents_at_stop": len(rows),
            "documents_after": 0,
            "document_count_basis": "fixture",
            "observations": rows,
            "process_lifetime": {
                "pid": pid,
                "started": started,
                "attached": started,
                "ended": time.time(),
                "exit_observed": True,
                "forced_stop": True,
                "exit_code": exit_code,
            },
        }


def exercise(base, file_limit):
    samples = []
    for index in range(ROLE_COUNT * TRIAL_COUNT):
        path = base / scenario_path(index)
        content = path.name.encode("ascii")
        path.write_bytes(content)
        samples.append({
            "path": str(path),
            "source_path": path,
            "load": path.read_bytes,
            "sha256": digest(content),
            "trial_index": index % TRIAL_COUNT,
        })
    session = FixtureSession(base, rejected_reopen="Part0007Edit00.SLDPRT")
    milestones = []
    measurements = prepare_reopens(session, samples, 1, file_limit, 4, on_trial_reopened=milestones.append)
    assert milestones == [0, 2, 3, 4, 5]
    assert all(len(group) <= file_limit for group in session.reopens)
    assert set(name for group in session.reopens for name in group) == {
        f"Part{index:04}Edit00.SLDPRT" for index in range(len(samples))
    }
    if file_limit == 8:
        assert len(session.reopens) == 3
        for group_number, group in enumerate(session.reopens):
            assert [int(name[4:8]) % TRIAL_COUNT for name in group] == [
                trial for trial in range(2 * group_number, 2 * group_number + 2) for _ in range(ROLE_COUNT)
            ]
    else:
        assert len(session.reopens) == 8
    for index, sample in enumerate(samples):
        candidate = sample["load"]()
        measure = measurements(index)
        _, initial = next(measure("solidworks", None, candidate, ".SLDPRT", "candidate"))
        _, reopened = next(measure("solidworks", None, candidate + b":edit", ".SLDPRT", "control"))
        assert initial["editor_source"] == scenario_path(index)
        assert reopened["reopen_source"] == f"Part{index:04}Edit00.SLDPRT"
        assert initial["pid"] != reopened["pid"]


if __name__ == "__main__":
    if sys.argv[1] == "--save-fixtures":
        paths = iter(sys.argv[2:])
        for source, saved in zip(paths, paths, strict=True):
            Path(saved).write_bytes(Path(source).read_bytes() + b":edit")
    else:
        exercise(Path(sys.argv[1]), int(sys.argv[2]))
