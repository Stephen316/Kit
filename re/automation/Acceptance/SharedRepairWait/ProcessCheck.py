import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT), str(ROOT / "re/automation"), str(ROOT / "src")]

from Supervisor import lock
from tests.CliResearch.CatalogueReplay.RepairTests import BuildCheckout, RepairEnv


def wait_for(predicate, child):
    deadline = time.monotonic() + 60
    while not predicate():
        if child.poll() is not None:
            output, error = child.communicate()
            raise AssertionError(output + error)
        if time.monotonic() > deadline:
            raise AssertionError("shared repair process did not reach its expected state")
        time.sleep(0.02)


def main():
    mode, directory = sys.argv[1], Path(sys.argv[2])
    directory.mkdir()
    capture = directory / "Capture"
    subprocess.run([sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
                    str(capture), "fresh_process", "--grouped"], check=True, stdout=subprocess.DEVNULL, timeout=60)
    checkout = BuildCheckout(directory, ROOT, CapturePriority=True)
    peer = checkout / "re/automation/InferenceGrid/RunFeatureCatalogue.py"
    peer.write_text(peer.read_text().replace("        WaitForModel(FixturePath)", "        pass", 1))
    subprocess.run(["git", "-C", str(checkout), "add", "."], check=True)
    subprocess.run(["git", "-C", str(checkout), "-c", "user.name=Shared repair fixture", "-c",
                    "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "Pin independent native peer"], check=True)
    state = directory / "SharedState"
    state.mkdir()
    profile = directory / "Profile.json"
    profile.write_text(json.dumps({"image": "sha256:" + "a" * 64,
        "modules": ["src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"],
        "guidance": "Preserve the evidenced decoder rule and measurements", "max_calls": 1}))
    environment = {**RepairEnv(directory, UseDocker=False), "KIT_CAPTURE_PRIORITY_FAIL_NOW": "1",
                   "PYTHONPATH": str(ROOT / "re/automation")}
    environment.pop("KIT_SOLIDWORKS_REPAIR_PROFILE", None)
    programme = directory / "Programme"
    prefix = [sys.executable, "-m", "KitCli", "run", "--root", str(checkout), "solidworks",
              "--capture-priority", "--directory", str(programme)]
    start = [*prefix, "--codex-repair", str(profile), "--repair-source", str(capture / "CatalogueResult.json"),
             "--repair-state", str(state), "--catalogue", "fixture", "--solidworks-host", str(directory / "Host.json")]
    descriptor = lock(state / "Repair.lock")
    child = subprocess.Popen(start, cwd=directory, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        wait_for(lambda: (directory / "NativeSecond.json").exists(), child)
        status_path = programme / "RepairQueue/Status.json"
        def waiting():
            return status_path.exists() and json.loads(status_path.read_bytes()).get("waiting_for_shared_repair") is True
        wait_for(waiting, child)
        assert not list(state.rglob("Request.json"))
        assert json.loads(status_path.read_bytes())["repair_blocked"] is False
        if mode == "changed":
            target = checkout / "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
            target.write_text("MODE = 2\n")
            subprocess.run(["git", "-C", str(checkout), "add", "."], check=True)
            subprocess.run(["git", "-C", str(checkout), "-c", "user.name=Shared repair fixture", "-c",
                            "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "Move pinned source while waiting"], check=True)
        if mode == "pause":
            reply = subprocess.run([*prefix, "--pause"], cwd=directory, env=environment,
                                   capture_output=True, text=True, timeout=30)
            assert reply.returncode == 0, reply.stdout + reply.stderr
            output, error = child.communicate(timeout=10)
            assert child.returncode == 0, output + error
            assert json.loads(output)["status"] == "paused"
            assert not list(state.rglob("Request.json"))
        os.close(descriptor)
        descriptor = None
        if mode == "pause":
            child = subprocess.Popen([*prefix, "--resume"], cwd=directory, env=environment,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        output, error = child.communicate(timeout=120)
        assert child.returncode == 2, output + error
        outcome = json.loads(output)
        assert outcome["repairs"]["waiting_for_shared_repair"] is False
        results = [json.loads(path.read_bytes()) for path in (programme / "RepairQueue").glob("*.Result.json")]
        assert all(not row.get("error", "").startswith("Busy:") for row in results)
        expected = 0 if mode == "changed" else 1
        assert len(list(state.rglob("Request.json"))) == expected
        assert (directory / "Calls.log").read_text().splitlines().count("codex") == expected
        if mode == "changed":
            assert any("checkout changed" in row.get("error", "") for row in results)
        print(json.dumps({"status": "passed", "scenario": mode, "calls": expected,
                          "native_advanced_while_locked": True}))
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if child.poll() is None:
            child.kill()
            child.wait(timeout=10)


if __name__ == "__main__":
    main()
