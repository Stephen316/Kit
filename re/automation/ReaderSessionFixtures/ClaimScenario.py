import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep, time


AUTOMATION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUTOMATION))

from CatalogueReader.Request import request_session
from CatalogueReader.Service import CatalogueReader
from Processes import process_start
from Records import digest, specification
from Sessions import read_bounded, write_private


def decode_member(session, packet, execution, *, result_path):
    (session / "Started").touch()
    if session.name.startswith("slow"):
        sleep(30)
    if session.name == "hold":
        wait_path(session / "Release")
    write_private(result_path, {"outcome": "completed", "records": {"execution": execution}})


class FixtureReader:
    state = ({}, {}, "claim-fixture")
    reader_initializations = 1

    def check(self):
        return self.state


def serve_fixture(root, scope):
    import types

    fixture = types.ModuleType("InferenceRunner")
    fixture.run_member = decode_member
    sys.modules[fixture.__name__] = fixture
    from CatalogueReader.Execute import execute_session

    reader = FixtureReader()
    identity = {"pid": os.getpid(), "reader_initializations": 1}
    source = Path(root) / "SourceIdentity"
    source_digest = source.read_text() if source.exists() else "claim-fixture"
    print(json.dumps({**identity, "status": "ready", "protocol": 1, "sdk_revision": reader.state[2], "reader_state_sha256": source_digest}), flush=True)
    for line in sys.stdin:
        frame = json.loads(line)
        try:
            result = execute_session(root, scope, frame["inference_session"], reader, frame["id"])
        except (ValueError, OSError) as error:
            response = {"status": "error", "error": str(error)}
        else:
            response = {"status": "ok", "result": result}
        print(json.dumps({**identity, "id": frame["id"], **response}), flush=True)


def wait_path(path):
    deadline = monotonic() + 15
    while not path.exists():
        if monotonic() >= deadline:
            raise RuntimeError(f"fixture path was not published: {path.name}")
        sleep(0.02)


def wait_request(reader, count):
    deadline = monotonic() + 15
    while True:
        paths = sorted((reader.endpoint / "Requests").glob("*.json"))
        if len(paths) == count:
            return paths
        if monotonic() >= deadline:
            raise RuntimeError("queued fixture request was not published")
        sleep(0.02)


def launch_worker(state, reader, name, pool):
    session = state / "sessions" / name
    session.mkdir()
    spec = specification({
        "id": f"rescan:{name}",
        "kind": "inference.rescan",
        "inputs": {},
        "options": {"source_format": "solidworks.sldprt"},
        "rule_version": "fixture",
        "tool_version": "fixture",
    })
    claim = state / "claims" / f"{name}.json"
    fingerprint = digest({"definition_hash": digest(spec), "dependencies": {}, "inputs": {}})
    write_private(claim, {"job": spec, "generation": 1, "attempt": 1, "fingerprint": fingerprint})
    write_private(session / "job.json", {
        "session_version": 1, "session": name, "pool": pool, "generation": 1, "attempt": 1,
        "job": spec, "inputs": {}, "dependencies": {}, "work": "work",
        "result": "result.json", "stop_at": time() + 60,
        "fingerprint": fingerprint,
    })
    process = subprocess.Popen(
        [sys.executable, "-B", __file__, "--worker", str(reader.endpoint), str(session)],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )
    write_private(session / "session.json", {
        "session": name, "pool": pool, "attempt": 1, "job_id": spec["id"],
        "claim_file": str(claim), "pid": process.pid, "process_start": process_start(process.pid, live=True),
    })
    (session / "Go").touch()
    return session, process


def fixture_config(directory):
    state = directory / "State"
    state.mkdir()
    (state / "claims").mkdir()
    root = directory / "Fixture"
    automation = root / "re" / "automation"
    automation.mkdir(parents=True)
    (automation / "SolidworksReader.py").write_text(
        "from runpy import run_path\n"
        f"run_path({__file__!r})['serve_fixture'](__import__('sys').argv[2], __import__('sys').argv[5])\n",
        encoding="utf-8",
    )
    write_private(directory / "CataloguePlan.json", {"catalogues": {"solidworks": {}}})
    registry = directory / "Registry.json"
    write_private(registry, {"runners": {"inference.rescan": {"argv": ["InferenceRunner.py"], "max_memory_mib": 512}}})
    config = directory / "Supervisor.json"
    write_private(config, {
        "state": str(state), "registry": str(registry), "controller": {},
        "pools": {"decode": {"max_sessions": 2}, "spare": {"max_sessions": 1}},
    })
    return state, root, config


def wait_worker(process, status):
    try:
        _, error = process.communicate(timeout=15)
        if (process.returncode == 0) != status:
            raise RuntimeError(error)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate(timeout=5)


def scenario(directory):
    state, root, config = fixture_config(directory)
    with CatalogueReader(directory, root, config, 0) as reader:
        slow, running = launch_worker(state, reader, "slow", "decode")
        wait_path(slow / "Started")
        queued, waiting = launch_worker(state, reader, "queued", "spare")
        wait_request(reader, 2)
        original_pid = reader.client.reader_pid
        write_private(state / "pauses.json", {"pools": {"decode": {"reason": "integration fixture"}}})
        wait_worker(running, False)
        wait_worker(waiting, True)
        if (slow / "result.json").exists() or not (queued / "result.json").exists():
            raise ValueError("cancelled work escaped the active claim gate")
        if reader.client.reader_pid == original_pid:
            raise ValueError("a cancelled claim did not replace its stopped reader")
        (state / "pauses.json").unlink()
        current, worker = launch_worker(state, reader, "after-cancel", "decode")
        wait_worker(worker, True)
        lost, active = launch_worker(state, reader, "slow-lost-owner", "decode")
        wait_path(lost / "Started")
        healthy, pending = launch_worker(state, reader, "healthy-owner", "spare")
        wait_request(reader, 2)
        active.kill()
        active.communicate(timeout=5)
        wait_worker(pending, True)
        if (lost / "result.json").exists() or not (healthy / "result.json").exists():
            raise ValueError("runner cancellation poisoned a healthy queued request")
    cancelled = read_bounded(directory / "SolidworksReaderSession.json")
    if cancelled["cancellations"][0]["reason"] != "resident inference pool is paused" or cancelled["requests"] != 5:
        raise ValueError("pool cancellation did not stop the owned active reader")
    if cancelled["cancellations"][1]["reason"] != "resident runner session has ended":
        raise ValueError("runner cancellation evidence was not retained")
    with CatalogueReader(directory, root, config, 0) as reader:
        held, holding = launch_worker(state, reader, "hold", "decode")
        wait_path(held / "Started")
        initial = wait_request(reader, 1)
        abandoned, queued = launch_worker(state, reader, "abandoned", "spare")
        request, = set(wait_request(reader, 2)) - set(initial)
        queued.kill()
        queued.communicate(timeout=5)
        (held / "Release").touch()
        wait_worker(holding, True)
        response = reader.endpoint / "Responses" / request.name
        wait_path(response)
        if read_bounded(response)["status"] != "cancelled" or (abandoned / "Started").exists():
            raise ValueError("an abandoned request reached the healthy resident reader")
        current, worker = launch_worker(state, reader, "resumed", "decode")
        wait_worker(worker, True)
        output = read_bounded(current / "result.json")
        if output["records"]["reader_session"]["pid"] != reader.client.reader_pid:
            raise ValueError("resumed claim did not finish in its new reader")
    resumed = read_bounded(directory / "SolidworksReaderSession.json")
    if resumed["requests"] != 2 or list((Path(resumed["directory"]) / "Requests").iterdir()):
        raise ValueError("mailbox retained settled requests")
    try:
        with CatalogueReader(directory, root, config, 0) as reader:
            drift, active = launch_worker(state, reader, "slow-drift", "decode")
            wait_path(drift / "Started")
            (root / "SourceIdentity").write_text("changed-source")
            current, pending = launch_worker(state, reader, "drift-queued", "spare")
            wait_request(reader, 2)
            active.kill()
            active.communicate(timeout=5)
            wait_worker(pending, False)
            if (current / "Started").exists() or (current / "result.json").exists():
                raise ValueError("replacement reader executed against changed source")
    except RuntimeError as error:
        if "resident reader lifetime failed" not in str(error):
            raise
    else:
        raise ValueError("replacement source drift did not fail the owner lifetime")
    failed = read_bounded(directory / "SolidworksReaderSession.json")
    if not any("replacement reader source differs" in error for error in failed["failures"]):
        raise ValueError("replacement source drift was not retained")
    print(json.dumps({"cancelled": cancelled["pid"], "resumed": resumed["pid"], "shutdown": resumed["returncode"]}))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        session = Path(sys.argv[3])
        wait_path(session / "Go")
        request_session(sys.argv[2], session)
    else:
        scenario(Path(sys.argv[1]).resolve())
