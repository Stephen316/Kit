import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Investigator.Storage import read, record, now
from Processes import process_start
from Supervisor import lock


def main(path):
    state = read(path)
    descriptor = None
    try:
        descriptor = lock(Path(state["shared"]) / "InvestigatorNative.lock")
        state.update(status="running", pid=os.getpid(), process_start=process_start(os.getpid()), started_at=now())
        record(path, state)
        result = subprocess.run(state["command"], cwd=state["root"], stdin=subprocess.DEVNULL, check=False)
        state.update(status="exited", exit_code=result.returncode, finished_at=now())
        report = Path(state["output"]) / "CatalogueResult.json"
        if report.is_file():
            state["catalogue_status"] = read(report).get("status")
    except BaseException as error:
        state.update(status="failed", error_class=type(error).__name__, finished_at=now())
        raise
    finally:
        record(path, state)
        if descriptor is not None:
            os.close(descriptor)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
