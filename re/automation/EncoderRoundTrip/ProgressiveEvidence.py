import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from ApplicationWorkers.ApplicationProtocol import write_new, write_record
from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import owned_path
from CheckpointEvidence import PIN_FILES, publish, recover_catalogue, validated_programme
from GapRepair.CatalogueBinding import bind_catalogue, validate_catalogue
from InferenceInputs import checksum, parse_metadata, read_file
from Investigator.Run import frozen
from Investigator.Storage import digest, git, now, read, record
from Processes import process_start
from Records import digest as record_digest
from StoreRead import read_store
from Supervisor import Busy, lock


JOB_FIELDS = (
    "id", "kind", "state", "generation", "fingerprint", "attempts", "receipt", "result", "reason",
)
TERMINAL = {"completed", "failed", "rejected"}
CHECKPOINT = re.compile(r"[0-9a-f]{64}")


def directory(value, exists=True):
    path = Path(value)
    if (not path.is_absolute() or path.resolve(strict=exists) != path
            or any(item.is_symlink() or item.is_junction() for item in (path, *path.parents))):
        raise ValueError("progressive evidence requires an absolute locally owned directory")
    return path


def authority(path, expected):
    raw = read_file(Path(path), 1024 * 1024)
    if digest(raw) != checksum(expected):
        raise ValueError("progressive evidence authority changed")
    value = parse_metadata(raw)
    if (set(value) != {"schema", "programme", "native_root", "native_revision",
                       "controller_revision", "pins", "directory"}
            or value["schema"] != 1 or set(value["pins"]) != PIN_FILES):
        raise ValueError("unexpected progressive evidence authority")
    programme = directory(value["programme"])
    native = directory(value["native_root"])
    output = directory(value["directory"], exists=False)
    if any(output.is_relative_to(path) or path.is_relative_to(output) for path in (programme, native, ROOT)):
        raise ValueError("progressive status and publications require their own private output directory")
    frozen(ROOT, value["controller_revision"])
    frozen(native, value["native_revision"])
    for root in (ROOT, native):
        shadow = git(root, "ls-files", "--others", "--", "re/automation", "src", "re/Fusion/Study")
        if any(name.endswith(".py") for name in shadow.splitlines()):
            raise ValueError("untracked Python cannot shadow the progressive evidence runtime")
    git(ROOT, "cat-file", "-e", value["controller_revision"] + ":re/automation/EncoderRoundTrip/ProgressiveEvidence.py")
    catalogue, plan, _, _ = validated_programme(programme, native, value["pins"])
    if plan["source_revision"] != value["native_revision"]:
        raise ValueError("progressive evidence native revision differs from the original authoring plan")
    return value, catalogue


def jobs(catalogue):
    store = catalogue / "Store"
    database = owned_path(store, "ledger.sqlite3")
    active, supplemental = {}, {}
    with read_store(database, None, (4,), timeout=0.25) as db:
        running = db.execute("SELECT COUNT(*) FROM jobs WHERE state='running'").fetchone()[0]
        limit = db.execute("SELECT value FROM settings WHERE key='max_running'").fetchone()[0]
        for row in db.execute(
            "SELECT id, generation, attempts, fingerprint, snapshot FROM jobs "
            "WHERE kind='capture.catalogue.solidworks.batch' AND state='running'"
        ):
            pin = checksum(json.loads(row["snapshot"])["inputs"]["cases"]["sha256"])
            path = owned_path(store, Path("objects") / pin[:2] / pin)
            raw = read_file(path, 1024 * 1024)
            if digest(raw) != pin:
                raise ValueError("active batch case roster changed")
            for case in parse_metadata(raw)["samples"]:
                identity = case["sample"]
                if identity != "solidworks:" + record_digest(case["case"])[:16]:
                    raise ValueError("active batch case identity differs")
                active[identity] = [row["id"], row["generation"], row["attempts"], row["fingerprint"]]
        for row in db.execute(
            "SELECT " + ", ".join(JOB_FIELDS) + " FROM jobs "
            "WHERE id LIKE 'checkpoint-intake:%' OR id LIKE 'checkpoint-decode:%'"
        ):
            supplemental[row["id"]] = dict(row)
    return active, supplemental, max(0, limit - running)


def sealed_candidates(catalogue):
    root = catalogue / "NativeCheckpoints"
    if not root.is_dir():
        return
    for path in sorted(root.glob("*/*.json")):
        if CHECKPOINT.fullmatch(path.stem) is None or CHECKPOINT.fullmatch(path.parent.name) is None:
            continue
        try:
            raw = read_file(owned_path(catalogue, path.relative_to(catalogue)), 1024 * 1024)
        except (OSError, ValueError):
            continue
        yield path, raw


def expected_samples(checkpoint):
    if not isinstance(checkpoint.get("outcomes"), dict):
        raise ValueError("checkpoint has no typed case outcomes")
    result = set()
    for identity, outcome in checkpoint["outcomes"].items():
        if CHECKPOINT.fullmatch(identity) is None:
            raise ValueError("checkpoint case digest is invalid")
        if outcome is None:
            result.add("solidworks:" + identity[:16])
    return result


def completed_snapshot(directory, descriptor, supplemental):
    report, _ = validate_catalogue(descriptor)
    samples = {}
    for identity, sample in report["samples"].items():
        accepted, decoder = [supplemental.get(job["id"]) for job in sample["jobs"]]
        if (accepted is None or decoder is None or accepted["state"] != "completed"
                or accepted["receipt"] != sample["jobs"][0]["receipt"]
                or accepted["result"] != sample["jobs"][0]["result"]):
            raise ValueError("published intake custody changed during decoder refresh")
        if decoder["state"] == "completed":
            from Artifacts import Artifacts
            from CatalogueReplay import completed_result
            _, result = completed_result(Artifacts(Path(descriptor["store"]), create=False), decoder)
            status = result["status"]
            if status not in {"read", "decode_unresolved", "decode_failed"}:
                raise ValueError("progressive decoder has no canonical authoring status")
            samples[identity] = {"jobs": [accepted, decoder], "native_verified": True,
                                 "status": status}
    if not samples:
        return None
    snapshot = {**report, "samples": samples, "native_verified_samples": len(samples)}
    destination = directory / "Completed" / record_digest(snapshot)
    destination.mkdir(parents=True, exist_ok=True)
    plan = destination / "AuthoringPlan.json"
    if not plan.exists():
        raw = read_file(Path(descriptor["plan"]), 16 * 1024 * 1024)
        if digest(raw) != descriptor["plan_sha256"]:
            raise ValueError("published author plan changed during decoder refresh")
        write_new(plan, raw)
    result = destination / "CatalogueResult.json"
    if not result.exists():
        write_record(result, snapshot)
    if read(result) != snapshot or digest(read_file(plan, 16 * 1024 * 1024)) != descriptor["plan_sha256"]:
        raise ValueError("completed progressive catalogue snapshot changed")
    return bind_catalogue(result, Path(descriptor["store"]))


class Watcher:
    def __init__(self, value, catalogue, authority_hash):
        self.value = value
        self.catalogue = catalogue
        self.output = Path(value["directory"])
        self.entries = self.output / "Entries"
        self.authority_hash = authority_hash
        self.pending = {}
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="checkpoint-intake")
        self.owner = {"pid": os.getpid(), "process_start": process_start(os.getpid()), "started_at": now()}

    def save(self, key, value):
        record(self.entries / (key + ".json"), value)

    def load(self, key):
        path = self.entries / (key + ".json")
        return read(path) if path.is_file() else {}

    def collect(self, wait=False):
        for key, (future, entry) in list(self.pending.items()):
            if not wait and not future.done():
                continue
            del self.pending[key]
            try:
                result = future.result()
            except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, subprocess.SubprocessError) as error:
                # Active ownership can legitimately disappear between observation and import.
                transient = isinstance(error, (OSError, sqlite3.Error, subprocess.TimeoutExpired)) or (
                    "no longer the active original batch" in str(error))
                failures = entry.get("transient_failures", 0) + 1
                state = "deferred" if transient and failures < 3 else "quarantined"
                self.save(key, {**entry, "state": state, "error_class": type(error).__name__,
                                "reason": str(error)[-2000:], "checked_at": now(),
                                "transient_failures": failures, "next_retry": time.time() + 10 * failures})
            else:
                descriptors = list(entry.get("published", []))
                if result["catalogue"] is not None and result["catalogue"] not in descriptors:
                    descriptors.append(result["catalogue"])
                updated = {key: value for key, value in entry.items()
                           if key not in {"error_class", "reason", "next_retry", "transient_failures"}}
                self.save(key, {**updated, "state": "published" if result["cases"] == entry["expected"] else "deferred",
                                "published": descriptors, "checked_at": now()})

    def recover(self, key, path, selected, old, supplemental):
        lineage = {
            "checkpoint-intake:" + record_digest([self.value["pins"]["ProgrammeCataloguePlan.json"], identity])
            for identity in selected
        }
        receipts = sorted((name, supplemental[name]["result"]) for name in lineage & supplemental.keys())
        recovery = digest(receipts)
        if not receipts or old.get("recovery_sha256") == recovery:
            return old
        result = recover_catalogue(self.value["programme"], self.value["native_root"], self.value["pins"],
                                   path, self.output / "Publications" / key, supplemental)
        updated = {**old, "recovery_sha256": recovery}
        if result is not None:
            descriptors = list(old.get("published", []))
            if result["catalogue"] not in descriptors:
                descriptors.append(result["catalogue"])
            updated.update(state="published" if result["cases"] == len(selected) else "deferred",
                           checkpoint=path.stem, published=descriptors, checked_at=now())
            self.save(key, updated)
        return updated

    def schedule(self, active, supplemental, slots):
        for path, raw in sealed_candidates(self.catalogue):
            key = digest([path.relative_to(self.catalogue).as_posix(), digest(raw)])
            old = self.load(key)
            if key in self.pending or old.get("state") in {"published", "quarantined"}:
                continue
            try:
                checkpoint = parse_metadata(raw)
                if record_digest(checkpoint) != path.stem or checkpoint.get("binding_sha256") != path.parent.name:
                    raise ValueError("sealed group does not match its content-addressed path")
                if checkpoint.get("exhausted") is not None:
                    self.save(key, {"state": "quarantined", "reason": "exhausted native group", "checkpoint": path.stem})
                    continue
                selected = expected_samples(checkpoint)
            except (ValueError, KeyError, TypeError) as error:
                self.save(key, {"state": "quarantined", "reason": str(error)[-1000:], "checkpoint": path.stem})
                continue
            try:
                old = self.recover(key, path, selected, old, supplemental)
            except (OSError, sqlite3.Error, Busy):
                continue
            except (ValueError, KeyError, TypeError) as error:
                self.save(key, {**old, "state": "quarantined", "reason": str(error)[-1000:],
                                "checkpoint": path.stem})
                continue
            if old.get("state") == "published" or len(self.pending) >= 2:
                continue
            available = {identity: active[identity] for identity in selected if identity in active}
            if not available or slots == 0:
                continue
            eligibility = digest([available, slots])
            if old.get("eligibility") == eligibility and old.get("state") != "preparing":
                if not old.get("next_retry") or time.time() < old["next_retry"]:
                    continue
            entry = {**old, "checkpoint": path.stem, "raw_sha256": digest(raw),
                     "eligibility": eligibility, "expected": len(available), "state": "preparing"}
            self.save(key, entry)
            future = self.executor.submit(
                publish, self.value["programme"], self.value["native_root"], self.value["pins"],
                path, self.output / "Publications" / key,
            )
            self.pending[key] = (future, entry)

    def status(self, active, supplemental, slots, state="watching"):
        catalogues, waits = {}, {}
        counts = {"published": 0, "deferred": 0, "quarantined": 0, "preparing": 0}
        for path in self.entries.glob("*.json"):
            entry = read(path)
            counts[entry["state"]] += 1
            descriptors = entry.get("published", [])
            if not descriptors:
                continue
            try:
                current = completed_snapshot(self.output, descriptors[-1], supplemental)
            except (OSError, ValueError, KeyError, TypeError) as error:
                record(self.output / "RefreshErrors" / path.name, {
                    "error_class": type(error).__name__, "reason": str(error)[-2000:], "checked_at": now(),
                })
                continue
            if current is not None:
                catalogues[current["sha256"]] = current
        for identity, job in supplemental.items():
            if job["kind"] == "catalogue.decode":
                waits[job["state"]] = waits.get(job["state"], 0) + 1
        record(self.output / "Status.json", {
            "schema": 1, "authority_sha256": self.authority_hash, **self.owner,
            "updated_at": now(), "state": state, "controller_revision": self.value["controller_revision"],
            "native_revision": self.value["native_revision"], "original_capture_cases_active": len(active),
            "available_controller_slots": slots, "checkpoint_counts": counts, "decoder_counts": waits,
            "pending_decoders": sum(count for state, count in waits.items() if state not in TERMINAL),
            "catalogues": [catalogues[key] for key in sorted(catalogues)],
        })

    def tick(self, once=False):
        self.collect()
        active, supplemental, slots = jobs(self.catalogue)
        self.schedule(active, supplemental, slots)
        if once:
            self.collect(wait=True)
            active, supplemental, slots = jobs(self.catalogue)
        self.status(active, supplemental, slots, "settled" if once else "watching")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Publish sealed native groups to the existing decoder pool")
    parser.add_argument("--authority", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--once", action="store_true")
    options = parser.parse_args(argv)
    if not 0.25 <= options.interval <= 60:
        parser.error("polling interval must stay between 0.25 and 60 seconds")
    value, catalogue = authority(options.authority, options.sha256)
    output = Path(value["directory"])
    output.mkdir(parents=True, exist_ok=True)
    descriptor = lock(output / "Watcher.lock")
    watcher = Watcher(value, catalogue, options.sha256)
    try:
        admitted = output / "Authority.json"
        sealed = {"authority_sha256": options.sha256, "authority": value}
        if admitted.is_file() and read(admitted) != sealed:
            raise ValueError("progressive output already belongs to another authority")
        if not admitted.is_file():
            write_record(admitted, sealed)
        while True:
            try:
                watcher.tick(options.once)
            except (OSError, ValueError, sqlite3.Error, Busy) as error:
                record(output / "LastError.json", {"error_class": type(error).__name__,
                                                   "reason": str(error)[-2000:], "checked_at": now()})
                if options.once:
                    raise
            if options.once:
                break
            time.sleep(options.interval)
    except KeyboardInterrupt:
        pass
    finally:
        watcher.executor.shutdown()
        watcher.collect()
        os.close(descriptor)


if __name__ == "__main__":
    main()
