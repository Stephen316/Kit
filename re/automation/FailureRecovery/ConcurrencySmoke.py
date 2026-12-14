import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from CaptureTools.Catalogue.SolidWorks.VerifySolid import VerifySolid
from Artifacts import Artifacts
from FailureRecovery import Commands
from FailureRecovery.Fingerprints import SourceFingerprint
from FailureRecovery.Store import RecoveryStore
from Investigator.CheckpointSmoke import pin, seal_fixture
from Ledger import Ledger
from Records import canonical, digest, read_record
from Sessions import write_private


def fixture(work):
    work.mkdir(parents=True)
    store = work / "Store"
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    case = ValidateSolid({"recipe": "P03"})
    host = {"executable": sys.executable, "interop_assembly": sys.executable,
            "verification_mode": "fresh_process", "desktop_workers": 2}
    _, archive = seal_fixture(work, case, host, {"fingerprint": digest(case)}, revision, seal_checkpoint=False)
    directory = archive.parent.parent
    verified = VerifySolid(case, directory)
    stage = work / "Intake" / "work"
    stage.mkdir(parents=True)
    bundle = stage / "bundle.dat"
    bundle.write_bytes(archive.read_bytes())
    report = stage / "Report.json"
    write_private(report, {"cases": [verified]})
    artifacts = {role: {"path": path.name, "sha256": pin(path), "size_bytes": path.stat().st_size}
                 for role, path in (("bundle", bundle), ("report", report))}
    capture = "fixture:capture"
    original = "fixture:decode"
    with Ledger(store, create=True) as ledger:
        ledger.submit({"id": capture, "kind": "capture.catalogue.solidworks.batch",
                       "tool_version": revision, "rule_version": "fixture@1", "inputs": {}})
        claim = ledger.claim("fixture:native-owner")
        records = {"cases": {"fixture": {"bundle_artifact": "bundle", "native_verified": True, "case": case}},
                   "source_pins": SourceFingerprint(ROOT, "native_validator")["files"]}
        accepted = {role: {key: value for key, value in item.items() if key != "path"} for role, item in artifacts.items()}
        for item in artifacts.values():
            assert ledger.objects.put_file(stage / item["path"]) == item["sha256"]
        result = {"result": {"outcome": "completed", "records": records, "artifacts": accepted},
                  "output_artifacts_version": 1, "output_artifacts": accepted}
        ledger.finish(capture, claim["lease_token"], "completed", None,
                      "authored qualification fixture", result_record={})
        old = ledger.status(capture)["jobs"][0]["receipt"]
        receipt = read_record(ledger.objects.path(old))
        receipt["result_sha256"] = ledger.objects.put_record(result)
        new = ledger.objects.put_record(receipt)
        ledger.db.execute("UPDATE jobs SET receipt=?,result=? WHERE id=?", (new, receipt["result_sha256"], capture))
        ledger.db.execute("UPDATE attempts SET receipt=? WHERE job_id=?", (new, capture))
        ledger.submit({"id": original, "kind": "catalogue.decode",
                       "tool_version": revision, "rule_version": "fixture@1", "depends_on": [capture],
                       "inputs": {"bundle": {"dependency": capture, "artifact": "bundle"}}})
    with RecoveryStore(store) as recovery:
        cluster = recovery.occurrence(
            {"stage": "public_decode_document", "error": "fixture", "native_code": None,
             "feature_family": "fixture", "validator_revision": "a" * 64, "provenance": "fixture"},
            {"job": original}, bundle.read_bytes(), {}, 0,
        )
    return store, cluster, original


def wait(path):
    end = time.monotonic() + 30
    while not path.exists():
        if time.monotonic() >= end:
            raise TimeoutError(path.name)
        time.sleep(0.05)


def queue(store, cluster, original, marker):
    from Controller import main

    prepare = Commands.PrepareCaptureSeal
    verify = Artifacts.verify
    with RecoveryStore(store) as recovery:
        occurrence = recovery.db.execute("SELECT artifact FROM failure_occurrences WHERE cluster=?", (cluster,)).fetchone()[0]

    def held_verify(objects, pin):
        if pin == occurrence:
            marker.with_name(marker.name + "Occurrence").touch()
            wait(marker.parent / "CacheWriteOccurrence")
        return verify(objects, pin)

    def held_prepare(*args):
        prepared = prepare(*args)
        marker.touch()
        wait(marker.parent / "CacheWriteSeal")
        return prepared

    Commands.PrepareCaptureSeal = held_prepare
    Artifacts.verify = held_verify
    sys.argv = ["Controller.py", "--store", str(store), "failure-replay", "--cluster", cluster, "--job", original]
    return main()


def cache(store, work, phase):
    with RecoveryStore(store) as recovery:
        key = digest("fixture cache key")
        first = recovery.put(key, "public_decode_document", "fixture", "fixture",
                             {"payload": {"status": "observed"}})
        assert recovery.get(key) == first
    (work / ("CacheWrite" + phase)).touch()


def recover_failed(store, cluster, original, baseline_job, proof):
    with Ledger(store) as ledger:
        definition = json.loads(ledger.db.execute("SELECT definition FROM jobs WHERE id=?", (original,)).fetchone()[0])
        seal = ledger.db.execute("SELECT seal FROM failure_replay_jobs WHERE job=?", (baseline_job,)).fetchone()[0]
        document = SourceFingerprint(ROOT, "public_decode_document")
        prior_source = SourceFingerprint(ROOT, "research_evidence")
        old_revision = digest([document, {**prior_source, "fixture": "historical lock-failing candidate"}])
        prior = digest([cluster, definition["inputs"]["bundle"], old_revision])
        job = "failure-replay:" + prior
        ledger.submit({**definition, "id": job, "tool_version": "failure-replay:" + old_revision, "max_attempts": 1})
        ledger.db.execute("INSERT INTO failure_replays VALUES (?,?,?,?,?)",
                          (prior, cluster, old_revision, canonical([job]), time.time()))
        ledger.db.execute("INSERT INTO failure_replay_jobs VALUES (?,?)", (job, seal))
        ledger.pool("fixture:decode", ["catalogue.decode"])
        while True:
            claim = ledger.claim("fixture:worker", "fixture:decode")
            active = claim["job"]["id"]
            if active == job:
                break
            ledger.finish(active, claim["lease_token"], "completed", None, "fixture settled", result_record={})
        ledger.finish(job, claim["lease_token"], "retry", None, "fixture write lock",
                      result_record={"stderr_tail": "FailureRecovery/Store.py\nsqlite3.OperationalError: database is locked"})
        failed = ledger.status(job)["jobs"][0]
        alternate = "fixture:alternate"
        changed = "fixture:changed"
        ledger.submit({**definition, "id": alternate})
        ledger.submit({**definition, "id": changed, "options": {"unapproved": True}})
    assert failed["state"] == "failed"
    with RecoveryStore(store) as recovery:
        signature = json.loads(recovery.db.execute("SELECT signature FROM failure_clusters WHERE cluster=?", (cluster,)).fetchone()[0])
        recovery.occurrence(signature, {"job": alternate}, b"alternate occurrence", {}, 0)
        recovery.occurrence(signature, {"job": changed}, b"changed occurrence", {}, 0)
    authority = proof.with_name("RetryAuthority.json")
    write_private(authority, {"schema": 1, "scope": "failure_replay_write_lock", "store": str(store),
                              "cluster": cluster, "failed_receipt": failed["receipt"], "fixes": Commands.FixPins(ROOT),
                              "proof": {"path": str(proof), "sha256": pin(proof)}})
    command = [sys.executable, "-B", str(ROOT / "re/automation/Controller.py"), "--store", str(store),
               "failure-replay", "--cluster", cluster, "--retry-receipt", failed["receipt"]]
    authorized = [*command, "--retry-authority", str(authority), "--retry-authority-sha256", pin(authority)]
    denied = subprocess.run([*command, "--job", original], capture_output=True, timeout=30)
    assert denied.returncode != 0 and b"operator authority pin" in denied.stderr
    first, repeated = (json.loads(subprocess.check_output([*authorized, "--job", target], timeout=30))["batches"][0]
                       for target in (original, alternate))
    changed_result = subprocess.run([*authorized, "--job", changed], capture_output=True, timeout=30)
    assert changed_result.returncode != 0 and b"failed replay does not bind" in changed_result.stderr
    assert first["recovered_failed_receipt"] == failed["receipt"] and first["seal"] == seal
    assert repeated["deduplicated"] and first["jobs"] == repeated["jobs"] and first["jobs"][0] != job
    with Ledger(store) as ledger:
        assert ledger.status(job)["jobs"][0] == failed
        assert ledger.status(first["jobs"][0])["jobs"][0]["state"] == "queued"
        assert ledger.db.execute("SELECT COUNT(*) FROM native_capture_seals").fetchone()[0] == 1


def exercise(work):
    store, cluster, original = fixture(work)
    argv = [sys.executable, "-B", __file__]
    peers = []
    try:
        for index in range(2):
            marker = work / f"ReplayPrepared{index}"
            peers.append(subprocess.Popen([*argv, "queue", str(store), cluster, original, str(marker)],
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        for index in range(2):
            wait(work / f"ReplayPrepared{index}Occurrence")
        subprocess.run([*argv, "cache", str(store), str(work), "Occurrence"], check=True, timeout=12)
        for index in range(2):
            wait(work / f"ReplayPrepared{index}")
        subprocess.run([*argv, "cache", str(store), str(work), "Seal"], check=True, timeout=12)
        receipts = []
        for peer in peers:
            stdout, stderr = peer.communicate(timeout=30)
            assert peer.returncode == 0, stderr.decode()
            receipts.append(json.loads(stdout))
    finally:
        for peer in peers:
            if peer.poll() is None:
                peer.terminate()
                peer.wait(timeout=10)
    batches = [item["batches"][0] for item in receipts]
    assert batches[0]["jobs"] == batches[1]["jobs"]
    assert sum(item.get("deduplicated", False) for item in batches) == 1
    with Ledger(store) as ledger:
        assert ledger.db.execute("SELECT COUNT(*) FROM failure_replay_jobs").fetchone()[0] == 1
        assert ledger.db.execute("SELECT COUNT(*) FROM native_capture_seals").fetchone()[0] == 1
        assert ledger.db.execute("SELECT COUNT(*) FROM failure_cache").fetchone()[0] == 1
        assert ledger.status(batches[0]["jobs"][0])["jobs"][0]["state"] == "queued"
    proof = work / "LockBoundaryProof.json"
    proof_data = {"status": "passed", "concurrent_replay_processes": 2, "fixes": Commands.FixPins(ROOT),
                  "cache_write_while_occurrence_verification_waited": True,
                  "cache_write_while_sealed_admissions_waited": True,
                  "original_concurrent_replay_jobs": 1, "native_seals": 1, "native_cad_launches": 0}
    write_private(proof, proof_data)
    recover_failed(store, cluster, original, batches[0]["jobs"][0], proof)
    write_private(work / "Proof.json", {**proof_data,
                  "failed_receipt_preserved_and_additive_retry_deduplicated": True})


if __name__ == "__main__":
    if sys.argv[1] == "queue":
        raise SystemExit(queue(Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5])))
    if sys.argv[1] == "cache":
        cache(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        exercise(Path(sys.argv[1]))
