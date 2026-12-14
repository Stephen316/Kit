import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]
from Investigator.Storage import read, record


def exercise(work, helpers):
    sys.path.insert(0, str(helpers))
    from tests.Research.SupervisorClient import SessionHost, FixtureJob
    work.mkdir(parents=True)
    pools = {"native": 4, "decoder": 4, "resolver": 4}
    kinds = {"capture.fixture": "native", "fixture.decode": "decoder", "fixture.repair": "resolver"}
    inactive = {"fixture.delayed": "delayed", "fixture.blocked": "blocked", "fixture.excluded": "excluded"}
    host = SessionHost(work, {**pools, **{pool: 2 for pool in inactive.values()}}, {**kinds, **inactive})
    host.Environment["PYTHONPATH"] = os.pathsep.join([str(ROOT / "re/automation"), str(ROOT / "src"), str(helpers)])
    host.Command = [sys.executable, str(ROOT / "re/automation/Supervisor.py"), "--config", str(host.ConfigFile)]
    registry = read(work / "Runners.json")
    for kind, entry in registry["runners"].items():
        entry.update(argv=[sys.executable, str(ROOT / "re/automation/Investigator/WeightedPeer.py"), "{session}"],
                     initial_peak_memory_mib=8192 if kind in inactive else 512 if kind.startswith("capture.") else 64,
                     max_memory_mib=8192 if kind in inactive else 1024)
    record(work / "Runners.json", registry)
    config = read(host.ConfigFile)
    record(host.ConfigFile, {**config, "reserved_memory_mib": 1048576})
    jobs = [FixtureJob(pool + ":" + str(index), kind, max_attempts=1,
                      lease_seconds=120, timeout_seconds=180, options={"hold_seconds": 12})
            for kind, pool in kinds.items() for index in range(4)]
    other_jobs = [FixtureJob("delayed:0", "fixture.delayed", max_attempts=2, retry_base_seconds=60,
                            options={"retry_once": True}),
                  FixtureJob("blocked:parent", "fixture.blocked", inputs={"missing": "missing-binding"}),
                  FixtureJob("blocked:child", "fixture.blocked", depends_on=["blocked:parent"]),
                  FixtureJob("excluded:0", "fixture.excluded")]
    gate = work / "ChunkGate.json"
    record(gate, {"store": str(host.StorePath.resolve()), "case_limit": 60,
                  "jobs": [job["id"] for job in jobs + other_jobs if job["id"] != "excluded:0"]})
    host.Environment["KIT_SOLIDWORKS_CATALOGUE_CHUNK"] = str(gate)
    host.SubmitJobs(jobs + other_jobs)
    pressure = host.RunIdle(IdleSeconds=1, MaxSeconds=4)
    if any(row.get("event") == "started" for row in pressure):
        raise RuntimeError("memory-pressure admission started a child")
    if any(host.ReadJob(job["id"])["attempts"] for job in jobs):
        raise RuntimeError("memory pressure consumed a queued attempt")
    record(host.ConfigFile, config)
    events = host.RunIdle(IdleSeconds=1, MaxSeconds=120)
    record(work / "Events.json", {"events": events})
    active = {}
    peaks = {pool: 0 for pool in pools}
    overlap = False
    decoder_pids = set()
    for row in events:
        if row.get("event") == "started":
            active[row["job"]] = row["pool"]
            if row["pool"] == "decoder":
                decoder_pids.add(row["pid"])
        elif row.get("event") == "finished":
            active.pop(row.get("job"), None)
        counts = {pool: sum(owner == pool for owner in active.values()) for pool in pools}
        peaks = {pool: max(peaks[pool], counts[pool]) for pool in pools}
        overlap |= all(count >= 2 for count in counts.values())
    if not overlap or len(decoder_pids) < 2:
        raise RuntimeError("distinct stage processes did not make concurrent progress: " + str(peaks))
    if any(host.ReadJob(job["id"])["state"] != "completed" for job in jobs):
        raise RuntimeError("weighted fairness starved an eligible stage")
    history = read(work / "SupervisorState/DurationHistory.json")
    if set(history["samples"]) != set(pools):
        raise RuntimeError("actual stage durations were not learned")
    stage = read(work / "SupervisorState/StageAdmission.json")
    if any(stage["admission"][pool]["ready"] for pool in inactive.values()):
        raise RuntimeError("blocked dependency retry delay or chunk exclusion reserved phantom stage progress")
    if host.ReadJob("delayed:0")["attempts"] != 1 or host.ReadJob("excluded:0")["attempts"] or host.ReadJob("blocked:child")["attempts"]:
        raise RuntimeError("nonclaimable jobs consumed an extra attempt")
    native = stage["admission"]["native"]
    if native["importance"] <= stage["admission"]["decoder"]["importance"] or not native["duration_samples"]:
        raise RuntimeError("native importance or measured duration weighting was not applied")
    record(work / "Proof.json", {"status": "passed", "real_supervisor": True, "real_claims_and_children": True,
        "multiple_workers_each_stage": overlap, "peak_stage_counts": peaks, "distinct_decoder_pids": len(decoder_pids),
        "native_importance": native["importance"], "duration_learning": True,
        "pressure_started_no_children": True, "pressure_consumed_no_attempts": True,
        "all_eligible_stages_completed": True, "cloud_calls": 0, "native_cad_launches": 0,
        "dependency_delay_and_chunk_gate_not_ready": True,
        "native_acceptance": "not_established"})


if __name__ == "__main__":
    exercise(Path(sys.argv[1]), Path(sys.argv[2]))
